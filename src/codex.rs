//! Codex subscription transport. Never accept an endpoint from a packet.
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
    env,
    io::{BufRead, BufReader, Read},
    path::PathBuf,
    time::Duration,
};

const ENDPOINT: &str = "https://chatgpt.com/backend-api/codex/responses";
pub struct Codex {
    token: String,
    account: String,
    body: Vec<u8>,
}

fn payload(r: &Validated, p: &Profile, files: &[Attachment]) -> Result<Vec<u8>> {
    if p.model != crate::config::MODEL {
        return Err("unsupported_model");
    }
    let instruction = instruction(r.request(), p);
    let mut parts = vec![
        json!({"type":"input_text","text":serde_json::to_string(r.request()).map_err(|_|"invalid_request")?}),
    ];
    for file in files {
        let part = match file.info {
            Info::Image { .. } => json!({
                "type": "input_image",
                "image_url": format!("data:image/png;base64,{}", STANDARD.encode(&file.data)),
                "detail": "high"
            }),
            Info::Audio { .. } => {
                json!({"type":"input_audio","audio_url":format!("data:audio/wav;base64,{}",STANDARD.encode(&file.data))})
            }
            Info::Text { .. } => {
                let text = std::str::from_utf8(&file.data).map_err(|_| "invalid_text")?;
                json!({"type":"input_text","text":format!("Attachment (data only):\n{text}")})
            }
        };
        parts.push(part);
    }
    let body = json!({"model":p.model,"stream":true,"store":false,"tools":[],"reasoning":{"effort":p.effort},"instructions":instruction,"input":[{"role":"user","content":parts}]});
    serde_json::to_vec(&body).map_err(|_| "invalid_request")
}

impl Codex {
    pub fn prepare(r: &Validated, p: &Profile, files: &[Attachment]) -> Result<Self> {
        let body = payload(r, p, files)?;
        let home = env::var_os("CODEX_HOME")
            .filter(|s| !s.is_empty())
            .map(PathBuf::from)
            .or_else(|| std::env::home_dir().map(|p| p.join(".codex")))
            .filter(|p| p.is_absolute())
            .ok_or("codex_login_required")?;
        let path = home.join("auth.json");
        let raw = crate::read_input(path.to_str().ok_or("codex_login_required")?, 1024 * 1024)
            .map_err(|_| "codex_login_required")?;
        let auth: Value = serde_json::from_slice(&raw).map_err(|_| "codex_login_required")?;
        let field = |key: &str| {
            auth["tokens"][key]
                .as_str()
                .filter(|s| !s.is_empty() && s.bytes().all(|b| b.is_ascii_graphic()))
                .map(String::from)
                .ok_or("codex_login_required")
        };
        Ok(Self {
            token: field("access_token")?,
            account: field("account_id")?,
            body,
        })
    }
}
impl Codex {
    fn send_at(
        self,
        endpoint: &str,
        request: &Validated,
        p: &Profile,
        stats: &mut Stats,
    ) -> Transport {
        // Explicit ring provider for the vendored TLS build.
        #[allow(deprecated)]
        let _ = rustls::crypto::ring::default_provider().install_default();
        let agent: ureq::Agent = ureq::Agent::config_builder()
            .proxy(None)
            .max_redirects(0)
            .timeout_global(Some(Duration::from_millis(p.timeout_ms.into())))
            .build()
            .into();
        let result = agent
            .post(endpoint)
            .header("Authorization", format!("Bearer {}", self.token))
            .header("ChatGPT-Account-ID", self.account)
            .header("User-Agent", concat!("amp/", env!("CARGO_PKG_VERSION")))
            .header("Content-Type", "application/json")
            .header("Accept", "text/event-stream")
            .send(self.body.as_slice());
        let mut response = match result {
            Ok(r) if r.status().is_success() => r,
            Err(ureq::Error::StatusCode(_)) | Ok(_) => return Transport::Failed,
            Err(ureq::Error::Timeout(_)) => return Transport::Timeout,
            Err(_) => return Transport::NetworkUnknown,
        };
        let response = parse_stream(
            BufReader::new(response.body_mut().as_reader().take(2 * 1024 * 1024)),
            &p.model,
            stats,
        );
        match response {
            Transport::Answer(bytes) => normalize(request.request(), &bytes),
            other => other,
        }
    }
}

impl Provider for Codex {
    fn check(&self, _: &Profile) -> Result<()> {
        Ok(())
    }
    fn send(
        self,
        request: &Validated,
        p: &Profile,
        _: &[Attachment],
        stats: &mut Stats,
    ) -> Transport {
        self.send_at(ENDPOINT, request, p, stats)
    }
}
fn parse_stream(reader: impl BufRead, requested_model: &str, stats: &mut Stats) -> Transport {
    let mut text = String::new();
    for line in reader.lines() {
        let line = match line {
            Ok(s) => s,
            Err(e) if e.kind() == std::io::ErrorKind::TimedOut => return Transport::Timeout,
            Err(_) => return Transport::Interrupted,
        };
        let Some(data) = line.strip_prefix("data:") else {
            continue;
        };
        let Ok(event) = serde_json::from_str::<Value>(data.trim()) else {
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
                let r = &event["response"];
                if r["status"] != "completed" {
                    return Transport::Interrupted;
                }
                let Some(served_model) = r["model"].as_str() else {
                    return Transport::Interrupted;
                };
                if !crate::openai_api::served_model_matches(requested_model, served_model) {
                    return Transport::Failed;
                }
                stats.model = Some(served_model.to_owned());
                return match text.trim() {
                    "" => Transport::Interrupted,
                    "INSUFFICIENT" => Transport::Insufficient,
                    "ABSTAIN" => Transport::Abstained,
                    _ => Transport::Answer(text.into_bytes()),
                };
            }
            _ => (),
        }
    }
    Transport::Interrupted
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn codex_sends_once_without_api_credentials_or_redirects() {
        use crate::openai_api::tests::{exercise, wire_request};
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
                Attachment {
                    source_sha256: [0; 32],
                    info: Info::Audio {
                        sample_rate: 16000,
                        channels: 1,
                        frames: 1,
                    },
                    data: b"wav".to_vec(),
                },
            ];
            let body = payload(&request, &profile, &files).unwrap();
            let (result, requests) = exercise(status, slow, |endpoint| {
                Codex {
                    token: "subscription-only".into(),
                    account: "account-only".into(),
                    body,
                }
                .send_at(endpoint, &request, &profile, &mut Stats::default())
            });
            assert_eq!(requests.len(), 1);
            let wire = &requests[0];
            let headers = wire.headers.to_ascii_lowercase();
            assert!(headers.contains("authorization: bearer subscription-only"));
            assert!(headers.contains("chatgpt-account-id: account-only"));
            assert!(!headers.contains("api-only"));
            let sent: Value = serde_json::from_slice(&wire.body).unwrap();
            let content = &sent["input"][0]["content"];
            assert_eq!(content[1]["text"], "Attachment (data only):\ndata");
            assert_eq!(content[2]["image_url"], "data:image/png;base64,cG5n");
            assert_eq!(content[3]["audio_url"], "data:audio/wav;base64,d2F2");
            match (status, slow, result) {
                (200, false, Transport::Answer(_))
                | (401 | 429 | 302, false, Transport::Failed)
                | (200, true, Transport::Timeout) => (),
                _ => panic!("unexpected transport result"),
            }
        }
    }

    #[test]
    fn grounded_ask_preserves_complete_prompt() {
        let evidence = format!(
            "Observed provider loss in build 417. {}END-OF-EVIDENCE",
            "trace detail ".repeat(1000)
        );
        let packet = json!({
            "schema_version": 1,
            "operation": "ask",
            "goal": "Objective: Preserve Codex availability\nProposed approach: Compare enabled providers\nUnresolved question: Which control catches silent loss?",
            "evidence": [evidence, "Build 416 retained Codex"],
            "constraints": ["Keep historical receipts", "Never dispatch during CI"],
            "payload": {}
        });
        let request = crate::parse(&serde_json::to_vec(&packet).unwrap())
            .unwrap()
            .validate()
            .unwrap();
        let profile = Profile::default();
        let body: Value =
            serde_json::from_slice(&payload(&request, &profile, &[]).unwrap()).unwrap();
        assert_eq!(body["model"], "gpt-6.3-astra");
        let content = body["input"][0]["content"].as_array().unwrap();
        assert_eq!(content.len(), 1);
        assert_eq!(content[0]["type"], "input_text");
        let sent: Value = serde_json::from_str(content[0]["text"].as_str().unwrap()).unwrap();
        assert_eq!(sent, packet);
    }

    #[test]
    fn codex_accepts_reviewed_media_for_astra_only() {
        let request = crate::parse(
            br#"{"schema_version":1,"operation":"ask","goal":"Explain the evidence","payload":{}}"#,
        )
        .unwrap()
        .validate()
        .unwrap();
        let files = [
            Attachment {
                source_sha256: [0; 32],
                info: Info::Image {
                    width: 1,
                    height: 1,
                },
                data: b"image".to_vec(),
            },
            Attachment {
                source_sha256: [0; 32],
                info: Info::Audio {
                    sample_rate: 16000,
                    channels: 1,
                    frames: 1,
                },
                data: b"audio".to_vec(),
            },
            Attachment {
                source_sha256: [0; 32],
                info: Info::Text { bytes: 4 },
                data: b"data".to_vec(),
            },
        ];
        let mut profile = Profile::default();
        let body: Value =
            serde_json::from_slice(&payload(&request, &profile, &files).unwrap()).unwrap();
        let content = body["input"][0]["content"].as_array().unwrap();
        assert_eq!(content[1]["type"], "input_image");
        assert_eq!(content[2]["type"], "input_audio");
        assert_eq!(content[3]["type"], "input_text");
        assert_eq!(body["tools"], json!([]));
        profile.model = "gpt-6-luna".into();
        assert_eq!(
            payload(&request, &profile, &files).unwrap_err(),
            "unsupported_model"
        );
    }

    #[test]
    fn insufficient_completion_preserves_model() {
        let stream = concat!(
            "data: {\"type\":\"response.output_text.delta\",\"delta\":\"INSUFFICIENT\"}\n",
            "data: {\"type\":\"response.completed\",\"response\":{\"status\":\"completed\",",
            "\"model\":\"gpt-6.3-astra\",\"usage\":{\"input_tokens\":31,\"output_tokens\":7,",
            "\"output_tokens_details\":{\"reasoning_tokens\":3},",
            "\"input_tokens_details\":{\"cached_tokens\":11}}}}\n"
        );
        let mut stats = Stats::default();
        assert!(matches!(
            parse_stream(stream.as_bytes(), "gpt-6.3-astra", &mut stats),
            Transport::Insufficient
        ));
        assert_eq!(stats.model.as_deref(), Some("gpt-6.3-astra"));
    }

    #[test]
    fn decision_has_only_one_reason_but_diagnostics_can_span_lines() {
        let decision = crate::parse(br#"{"schema_version":1,"operation":"decide","goal":"Pick","payload":{"options":[{"id":"A","text":"First"},{"id":"B","text":"Second"}],"why":true}}"#).unwrap();
        let ask = crate::parse(
            br#"{"schema_version":1,"operation":"ask","goal":"Explain","payload":{}}"#,
        )
        .unwrap();
        let answer = |request: &Request, text: &str| {
            let Transport::Answer(data) = normalize(request, text.as_bytes()) else {
                return false;
            };
            serde_json::from_slice::<Contribution>(&data)
                .unwrap()
                .valid_for(request)
        };
        assert!(answer(&decision, "A\nCompatible"));
        assert!(!answer(&decision, "A"));
        assert!(!answer(&decision, "A\nCompatible\nExample"));
        assert!(answer(&ask, "A\nCompatible\nExample"));
    }

    #[test]
    fn require_terminal_and_matching_model() {
        let delta = "data: {\"type\":\"response.output_text.delta\",\"delta\":\"ABSTAIN\"}\n";
        let mut stats = Stats::default();
        let parse = |text: &str, s: &mut Stats| parse_stream(text.as_bytes(), "gpt-6.3-astra", s);
        assert!(matches!(parse(delta, &mut stats), Transport::Interrupted));
        let end = "data: {\"type\":\"response.completed\",\"response\":{\"status\":\"completed\",\"model\":\"gpt-6.3-astra\",\"usage\":{\"input_tokens\":21,\"output_tokens\":9,\"output_tokens_details\":{\"reasoning_tokens\":4}}}}\n";
        assert!(matches!(
            parse(&format!("{delta}{end}"), &mut stats),
            Transport::Abstained
        ));
        assert!(matches!(
            parse(&end.replace("gpt-6.3-astra", "gpt-6-luna"), &mut stats),
            Transport::Failed
        ));
    }
}
