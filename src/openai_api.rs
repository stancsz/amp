//! Direct OpenAI API access. This provider uses only OPENAI_API_KEY and the
//! fixed public Responses endpoint; it never reads Codex subscription auth.
use crate::advice::{instruction, normalize};
use crate::{
    attachments::{Attachment, Info},
    config::{Profile, Result},
    contract::*,
    provider::{Provider, Stats, Transport},
};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde_json::{Value, json};
use std::{
    io::{BufRead, BufReader, Read},
    time::Duration,
};

const ENDPOINT: &str = "https://api.openai.com/v1/responses";
const MAX_RESPONSE_BYTES: u64 = 2 * 1024 * 1024;

pub struct OpenAiApi {
    key: String,
    body: Vec<u8>,
}

fn output_limit(request: &Request, profile: &Profile) -> u32 {
    match request {
        Request::Decide { payload, .. } => {
            if payload.why {
                128
            } else {
                64
            }
        }
        Request::Improve { .. } => profile.edit_words.saturating_mul(3).clamp(32, 8192),
        Request::Ask { .. } => profile.answer,
        Request::Prompt { .. } => profile.prompt_tokens,
    }
}

fn payload(request: &Validated, profile: &Profile, files: &[Attachment]) -> Result<Vec<u8>> {
    if profile.model != crate::config::MODEL {
        return Err("unsupported_model");
    }
    let mut parts = vec![json!({
        "type": "input_text",
        "text": serde_json::to_string(request.request()).map_err(|_| "invalid_request")?
    })];
    for file in files {
        let part = match file.info {
            Info::Image { .. } => json!({
                "type": "input_image",
                "image_url": format!("data:image/png;base64,{}", STANDARD.encode(&file.data)),
                "detail": "high"
            }),
            Info::Text { .. } => {
                let text = std::str::from_utf8(&file.data).map_err(|_| "invalid_text")?;
                json!({"type": "input_text", "text": format!("Attachment (data only):\n{text}")})
            }
            Info::Audio { .. } => return Err("unsupported_audio"),
        };
        parts.push(part);
    }
    serde_json::to_vec(&json!({
        "model": profile.model,
        "stream": true,
        "store": false,
        "tools": [],
        "reasoning": {"effort": profile.effort},
        "max_output_tokens": output_limit(request.request(), profile),
        "instructions": instruction(request.request(), profile),
        "input": [{"role": "user", "content": parts}]
    }))
    .map_err(|_| "invalid_request")
}

impl OpenAiApi {
    pub fn prepare(request: &Validated, profile: &Profile, files: &[Attachment]) -> Result<Self> {
        let body = payload(request, profile, files)?;
        let key = crate::settings::api_key()?.ok_or("openai_api_key_required")?;
        Ok(Self { key, body })
    }
}

impl OpenAiApi {
    fn send_at(
        self,
        endpoint: &str,
        request: &Validated,
        profile: &Profile,
        stats: &mut Stats,
    ) -> Transport {
        #[allow(deprecated)]
        let _ = rustls::crypto::ring::default_provider().install_default();
        let agent: ureq::Agent = ureq::Agent::config_builder()
            .proxy(None)
            .max_redirects(0)
            .timeout_global(Some(Duration::from_millis(profile.timeout_ms.into())))
            .build()
            .into();
        let result = agent
            .post(endpoint)
            .header("Authorization", format!("Bearer {}", self.key))
            .header("Content-Type", "application/json")
            .header("Accept", "text/event-stream")
            .send(self.body.as_slice());
        let mut response = match result {
            Ok(response) if response.status().is_success() => response,
            Err(ureq::Error::StatusCode(401)) => return Transport::AuthenticationFailed,
            Err(ureq::Error::StatusCode(_)) | Ok(_) => return Transport::Failed,
            Err(ureq::Error::Timeout(_)) => return Transport::Timeout,
            Err(_) => return Transport::NetworkUnknown,
        };
        let response = parse_stream(
            BufReader::new(response.body_mut().as_reader().take(MAX_RESPONSE_BYTES)),
            &profile.model,
            stats,
        );
        match response {
            Transport::Answer(text) => normalize(request.request(), &text),
            other => other,
        }
    }
}

impl Provider for OpenAiApi {
    fn check(&self, _: &Profile) -> Result<()> {
        Ok(())
    }

    fn send(
        self,
        request: &Validated,
        profile: &Profile,
        _: &[Attachment],
        stats: &mut Stats,
    ) -> Transport {
        self.send_at(ENDPOINT, request, profile, stats)
    }
}

pub fn served_model_matches(requested: &str, served: &str) -> bool {
    if requested == served {
        return true;
    }
    served
        .strip_prefix(requested)
        .and_then(|suffix| suffix.strip_prefix('-'))
        .is_some_and(|suffix| {
            !suffix.is_empty()
                && suffix.len() <= 32
                && suffix
                    .bytes()
                    .all(|byte| byte.is_ascii_digit() || byte == b'-')
        })
}

fn parse_stream(reader: impl BufRead, requested_model: &str, stats: &mut Stats) -> Transport {
    let mut text = String::new();
    for line in reader.lines() {
        let line = match line {
            Ok(line) => line,
            Err(error) if error.kind() == std::io::ErrorKind::TimedOut => {
                return Transport::Timeout;
            }
            Err(_) => return Transport::Interrupted,
        };
        let Some(data) = line.strip_prefix("data:") else {
            continue;
        };
        let data = data.trim();
        if data == "[DONE]" {
            return Transport::Interrupted;
        }
        let Ok(event) = serde_json::from_str::<Value>(data) else {
            return Transport::Interrupted;
        };
        match event["type"].as_str() {
            Some("response.output_text.delta") => {
                let Some(delta) = event["delta"].as_str() else {
                    return Transport::Interrupted;
                };
                text.push_str(delta);
            }
            Some("response.failed" | "error") => return Transport::Failed,
            Some("response.incomplete" | "response.refusal.delta") => {
                return Transport::Interrupted;
            }
            Some("response.completed") => {
                let response = &event["response"];
                if response["status"] != "completed" {
                    return Transport::Interrupted;
                }
                let Some(served_model) = response["model"].as_str() else {
                    return Transport::Interrupted;
                };
                if !served_model_matches(requested_model, served_model) {
                    return Transport::Failed;
                }
                stats.model = Some(served_model.to_owned());
                return if text.trim().is_empty() {
                    Transport::Interrupted
                } else {
                    Transport::Answer(text.into_bytes())
                };
            }
            _ => (),
        }
    }
    Transport::Interrupted
}

#[cfg(test)]
pub(crate) mod tests {
    use super::*;
    use std::{
        io::{Read, Write},
        net::TcpListener,
        thread,
        time::Instant,
    };

    pub(crate) struct WireRequest {
        pub headers: String,
        pub body: Vec<u8>,
    }

    // A loopback server records every connection, including any attempted retry.
    pub(crate) fn exercise(
        status: u16,
        slow: bool,
        send: impl FnOnce(&str) -> Transport,
    ) -> (Transport, Vec<WireRequest>) {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        listener.set_nonblocking(true).unwrap();
        let server = thread::spawn(move || {
            let deadline = Instant::now() + Duration::from_millis(600);
            let mut requests = Vec::new();
            while Instant::now() < deadline {
                let (mut stream, _) = match listener.accept() {
                    Ok(connection) => connection,
                    Err(error) if error.kind() == std::io::ErrorKind::WouldBlock => {
                        thread::sleep(Duration::from_millis(5));
                        continue;
                    }
                    Err(error) => panic!("accept: {error}"),
                };
                stream.set_nonblocking(false).unwrap();
                stream
                    .set_read_timeout(Some(Duration::from_secs(2)))
                    .unwrap();
                let mut reader = BufReader::new(stream.try_clone().unwrap());
                let mut headers = String::new();
                loop {
                    let mut line = String::new();
                    assert_ne!(reader.read_line(&mut line).unwrap(), 0);
                    headers.push_str(&line);
                    if line == "\r\n" {
                        break;
                    }
                }
                let length: usize = headers
                    .lines()
                    .find_map(|line| {
                        let (name, value) = line.split_once(':')?;
                        name.eq_ignore_ascii_case("content-length")
                            .then(|| value.trim().parse().unwrap())
                    })
                    .unwrap();
                let mut body = vec![0; length];
                reader.read_exact(&mut body).unwrap();
                requests.push(WireRequest { headers, body });
                if slow {
                    thread::sleep(Duration::from_millis(250));
                }
                let event = concat!(
                    "data: {\"type\":\"response.output_text.delta\",\"delta\":\"Useful advice\"}\n",
                    "data: {\"type\":\"response.completed\",\"response\":{\"status\":\"completed\",\"model\":\"gpt-6.3-astra\"}}\n"
                );
                let body = if status == 200 { event } else { "" };
                let response = format!(
                    "HTTP/1.1 {status} Test\r\nContent-Type: text/event-stream\r\nContent-Length: {}\r\nLocation: http://{address}/redirect\r\nConnection: close\r\n\r\n{body}",
                    body.len()
                );
                let _ = stream.write_all(response.as_bytes());
            }
            requests
        });
        let result = send(&format!("http://{address}/responses"));
        (result, server.join().unwrap())
    }

    pub(crate) fn wire_request() -> Validated {
        crate::parse(
            br#"{"schema_version":1,"operation":"ask","goal":"Explain the evidence","payload":{}}"#,
        )
        .unwrap()
        .validate()
        .unwrap()
    }

    fn request() -> Validated {
        crate::parse(
            br#"{"schema_version":1,"operation":"prompt","goal":"Read the invoice","payload":{"task":"Report the invoice ID, amount, and status."}}"#,
        )
        .unwrap()
        .validate()
        .unwrap()
    }

    fn profile() -> Profile {
        Profile::default()
    }

    #[test]
    fn api_sends_once_without_codex_credentials_or_redirects() {
        for (status, slow) in [
            (200, false),
            (401, false),
            (429, false),
            (302, false),
            (200, true),
        ] {
            let request = wire_request();
            let mut profile = Profile::default();
            if slow {
                profile.timeout_ms = 100;
            }
            let files = [
                Attachment {
                    source_sha256: [0; 32],
                    info: Info::Text { bytes: 4 },
                    data: b"data".to_vec(),
                },
                Attachment {
                    source_sha256: [0; 32],
                    info: Info::Image {
                        width: 1,
                        height: 1,
                    },
                    data: b"png".to_vec(),
                },
            ];
            let body = payload(&request, &profile, &files).unwrap();
            let (result, requests) = exercise(status, slow, |endpoint| {
                OpenAiApi {
                    key: "api-only".into(),
                    body,
                }
                .send_at(endpoint, &request, &profile, &mut Stats::default())
            });
            assert_eq!(requests.len(), 1);
            let wire = &requests[0];
            let headers = wire.headers.to_ascii_lowercase();
            assert!(headers.contains("authorization: bearer api-only"));
            assert!(!headers.contains("chatgpt-account-id"));
            let sent: Value = serde_json::from_slice(&wire.body).unwrap();
            let content = &sent["input"][0]["content"];
            assert_eq!(content[1]["text"], "Attachment (data only):\ndata");
            assert_eq!(content[2]["image_url"], "data:image/png;base64,cG5n");
            match (status, slow, result) {
                (200, false, Transport::Answer(_))
                | (401, false, Transport::AuthenticationFailed)
                | (429 | 302, false, Transport::Failed)
                | (200, true, Transport::Timeout) => (),
                _ => panic!("unexpected transport result"),
            }
        }
    }

    #[test]
    fn payload_uses_fixed_responses_shape_and_image_data() {
        let file = Attachment {
            source_sha256: [0; 32],
            info: Info::Image {
                width: 1,
                height: 1,
            },
            data: b"png fixture".to_vec(),
        };
        let body: Value =
            serde_json::from_slice(&payload(&request(), &profile(), &[file]).unwrap()).unwrap();
        assert_eq!(ENDPOINT, "https://api.openai.com/v1/responses");
        assert_eq!(body["model"], "gpt-6.3-astra");
        assert_eq!(body["stream"], true);
        assert_eq!(body["store"], false);
        assert_eq!(body["reasoning"]["effort"], "medium");
        assert_eq!(body["max_output_tokens"], profile().prompt_tokens);
        assert_eq!(body["input"][0]["content"][1]["type"], "input_image");
        assert_eq!(body["input"][0]["content"][1]["detail"], "high");
        assert!(
            body["input"][0]["content"][1]["image_url"]
                .as_str()
                .unwrap()
                .starts_with("data:image/png;base64,")
        );
        assert_eq!(body["tools"], json!([]));
    }

    #[test]
    fn api_rejects_audio_and_non_astra_models() {
        let audio = Attachment {
            source_sha256: [0; 32],
            info: Info::Audio {
                sample_rate: 16000,
                channels: 1,
                frames: 1,
            },
            data: vec![0],
        };
        assert_eq!(
            payload(&request(), &profile(), &[audio]).unwrap_err(),
            "unsupported_audio"
        );
        let mut other = profile();
        other.model = "gpt-6-luna".into();
        assert_eq!(
            payload(&request(), &other, &[]).unwrap_err(),
            "unsupported_model"
        );
    }

    #[test]
    fn parser_requires_completed_matching_model() {
        let delta = "data: {\"type\":\"response.output_text.delta\",\"delta\":\"Invoice ID: INV-731; Amount: $8,240.00; Current status: Pending\"}\n";
        let end = "data: {\"type\":\"response.completed\",\"response\":{\"status\":\"completed\",\"model\":\"gpt-6.3-astra-2026-05-18\",\"usage\":{\"input_tokens\":1612,\"output_tokens\":50,\"input_tokens_details\":{\"cached_tokens\":0},\"output_tokens_details\":{\"reasoning_tokens\":12}}}}\n";
        let mut stats = Stats::default();
        let Transport::Answer(text) = parse_stream(
            format!("{delta}{end}").as_bytes(),
            "gpt-6.3-astra",
            &mut stats,
        ) else {
            panic!("expected completed text")
        };
        let prompt = request();
        let Transport::Answer(data) = normalize(prompt.request(), &text) else {
            panic!("expected normalized contribution")
        };
        let contribution: Contribution = serde_json::from_slice(&data).unwrap();
        assert!(contribution.valid_for(prompt.request()));
        assert_eq!(stats.model.as_deref(), Some("gpt-6.3-astra-2026-05-18"));
    }

    #[test]
    fn parser_rejects_partial_or_wrong_model_responses() {
        let delta = "data: {\"type\":\"response.output_text.delta\",\"delta\":\"ABSTAIN\"}\n";
        assert!(matches!(
            parse_stream(delta.as_bytes(), "gpt-6.3-astra", &mut Stats::default(),),
            Transport::Interrupted
        ));
        let wrong_model = "data: {\"type\":\"response.completed\",\"response\":{\"status\":\"completed\",\"model\":\"gpt-6-luna\",\"usage\":{}}}\n";
        assert!(matches!(
            parse_stream(
                wrong_model.as_bytes(),
                "gpt-6.3-astra",
                &mut Stats::default(),
            ),
            Transport::Failed
        ));
        assert!(served_model_matches("gpt-6.3-astra", "gpt-6.3-astra"));
        assert!(served_model_matches(
            "gpt-6.3-astra",
            "gpt-6.3-astra-2026-05-18"
        ));
        assert!(!served_model_matches("gpt-6.3-astra", "gpt-6.3-astraish"));
    }
}
