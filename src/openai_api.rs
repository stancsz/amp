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
    env,
    io::{BufRead, BufReader, Read},
    time::{Duration, Instant},
};

const ENDPOINT: &str = crate::settings::OPENAI_ENDPOINT;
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
    if !matches!(
        profile.model.as_str(),
        "gpt-6.3-astra" | "gpt-6.2-astra" | "gpt-6-luna" | "gpt-6.2-sol"
    ) {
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
        let key = env::var("OPENAI_API_KEY")
            .ok()
            .filter(|key| !key.is_empty() && key.bytes().all(|byte| byte.is_ascii_graphic()))
            .ok_or("openai_api_key_required")?;
        Ok(Self { key, body })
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
        #[allow(deprecated)]
        let _ = rustls::crypto::ring::default_provider().install_default();
        let agent: ureq::Agent = ureq::Agent::config_builder()
            .proxy(None)
            .max_redirects(0)
            .timeout_global(Some(Duration::from_millis(profile.timeout_ms.into())))
            .build()
            .into();
        let start = Instant::now();
        let result = agent
            .post(ENDPOINT)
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
            start,
        );
        match response {
            Transport::Answer(text) => normalize(request.request(), &text),
            other => other,
        }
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

fn parse_stream(
    reader: impl BufRead,
    requested_model: &str,
    stats: &mut Stats,
    start: Instant,
) -> Transport {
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
                stats
                    .first_text_ms
                    .get_or_insert(start.elapsed().as_millis() as u64);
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
                let usage = &response["usage"];
                stats.input_tokens = usage["input_tokens"].as_u64();
                stats.output_tokens = usage["output_tokens"].as_u64();
                stats.reasoning_tokens =
                    usage["output_tokens_details"]["reasoning_tokens"].as_u64();
                stats.cached_tokens = usage["input_tokens_details"]["cached_tokens"].as_u64();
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
mod tests {
    use super::*;
    use std::time::Instant;

    fn request() -> Validated {
        crate::parse(
            br#"{"schema_version":1,"operation":"prompt","goal":"Read the invoice","payload":{"task":"Report the invoice ID, amount, and status."}}"#,
        )
        .unwrap()
        .validate()
        .unwrap()
    }

    fn profile(model: &str) -> Profile {
        crate::config::resolve(
            &std::collections::BTreeMap::from([
                ("model".into(), model.into()),
                ("prompt-tokens".into(), "600".into()),
                ("effort".into(), "low".into()),
            ]),
            Operation::Prompt,
        )
        .unwrap()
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
            serde_json::from_slice(&payload(&request(), &profile("gpt-6-luna"), &[file]).unwrap())
                .unwrap();
        assert_eq!(ENDPOINT, "https://api.openai.com/v1/responses");
        assert_eq!(body["model"], "gpt-6-luna");
        assert_eq!(body["stream"], true);
        assert_eq!(body["store"], false);
        assert_eq!(body["reasoning"]["effort"], "low");
        assert_eq!(body["max_output_tokens"], 600);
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
    fn parser_requires_completed_matching_model_and_preserves_usage() {
        let delta = "data: {\"type\":\"response.output_text.delta\",\"delta\":\"Invoice ID: INV-731; Amount: $8,240.00; Current status: Pending\"}\n";
        let end = "data: {\"type\":\"response.completed\",\"response\":{\"status\":\"completed\",\"model\":\"gpt-6-luna-2026-05-18\",\"usage\":{\"input_tokens\":1612,\"output_tokens\":50,\"input_tokens_details\":{\"cached_tokens\":0},\"output_tokens_details\":{\"reasoning_tokens\":12}}}}\n";
        let mut stats = Stats::default();
        let Transport::Answer(text) = parse_stream(
            format!("{delta}{end}").as_bytes(),
            "gpt-6-luna",
            &mut stats,
            Instant::now(),
        ) else {
            panic!("expected completed text")
        };
        let prompt = request();
        let Transport::Answer(data) = normalize(prompt.request(), &text) else {
            panic!("expected normalized contribution")
        };
        let contribution: Contribution = serde_json::from_slice(&data).unwrap();
        assert!(contribution.valid_for(prompt.request()));
        assert_eq!(stats.model.as_deref(), Some("gpt-6-luna-2026-05-18"));
        assert_eq!(stats.input_tokens, Some(1612));
        assert_eq!(stats.output_tokens, Some(50));
        assert_eq!(stats.reasoning_tokens, Some(12));
        assert_eq!(stats.cached_tokens, Some(0));
    }

    #[test]
    fn parser_rejects_partial_or_wrong_model_responses() {
        let delta = "data: {\"type\":\"response.output_text.delta\",\"delta\":\"ABSTAIN\"}\n";
        assert!(matches!(
            parse_stream(
                delta.as_bytes(),
                "gpt-6-luna",
                &mut Stats::default(),
                Instant::now()
            ),
            Transport::Interrupted
        ));
        let wrong_model = "data: {\"type\":\"response.completed\",\"response\":{\"status\":\"completed\",\"model\":\"gpt-6.3-astra\",\"usage\":{}}}\n";
        assert!(matches!(
            parse_stream(
                wrong_model.as_bytes(),
                "gpt-6-luna",
                &mut Stats::default(),
                Instant::now()
            ),
            Transport::Failed
        ));
        assert!(served_model_matches("gpt-6-luna", "gpt-6-luna"));
        assert!(served_model_matches("gpt-6-luna", "gpt-6-luna-2026-05-18"));
        assert!(!served_model_matches("gpt-6-luna", "gpt-6-lunaish"));
    }
}
