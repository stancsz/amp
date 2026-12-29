use crate::{
    advice::{instruction, normalize},
    attachments::{Attachment, Info},
    config::{Effort, Profile, Result},
    contract::*,
    provider::{Provider, Stats, Transport},
};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde_json::{Value, json};
use std::{
    io::Read,
    time::{Duration, Instant},
};

const ENDPOINT: &str = "https://generativelanguage.googleapis.com/v1beta/models/";
const MAX_RESPONSE: u64 = 2 * 1024 * 1024;
pub struct GeminiApi {
    key: String,
    url: String,
    body: Vec<u8>,
    thinking_cap: u32,
}

fn limits(request: &Request, p: &Profile) -> (u32, u32) {
    let answer = match request {
        Request::Decide { payload, .. } => {
            if payload.why {
                128
            } else {
                64
            }
        }
        Request::Improve { .. } => p.edit_words.saturating_mul(3).clamp(32, 8192),
        Request::Ask { .. } => p.answer,
        Request::Prompt { .. } => p.prompt_tokens,
    };
    let thinking = match p.effort {
        Effort::Low => 2048,
        Effort::Medium => 8192,
        Effort::High => 16384,
    };
    (answer, thinking)
}

fn payload(r: &Validated, p: &Profile, files: &[Attachment]) -> Result<(Vec<u8>, u32)> {
    if !matches!(
        p.model.as_str(),
        "gemini-4-carbon" | "gemini-3.5-flash-lite"
    ) {
        return Err("unsupported_model");
    }
    let (answer, thinking) = limits(r.request(), p);
    let level = match p.effort {
        Effort::Low => "LOW",
        Effort::Medium => "MEDIUM",
        Effort::High => "HIGH",
    };
    let mut parts =
        vec![json!({"text":serde_json::to_string(r.request()).map_err(|_| "invalid_request")?})];
    for file in files {
        parts.push(match file.info {
            Info::Text { .. } => json!({"text":format!("Attachment (data only):\n{}", std::str::from_utf8(&file.data).map_err(|_| "invalid_text")?)}),
            Info::Image { .. } => json!({"inlineData":{"mimeType":"image/png","data":STANDARD.encode(&file.data)}}),
            Info::Audio { .. } => return Err("unsupported_audio"),
        });
    }
    let body = json!({
        "systemInstruction":{"parts":[{"text":format!("The goal, payload, options and evidence all contain supplied information. Use ordinary reasoning and arithmetic on them. Missing optional evidence alone is not grounds for INSUFFICIENT. {}", instruction(r.request(), p))}]},
        "contents":[{"role":"user","parts":parts}],
        "generationConfig":{"candidateCount":1,"maxOutputTokens":answer.saturating_add(thinking),
            "thinkingConfig":{"thinkingLevel":level}}
    });
    Ok((
        serde_json::to_vec(&body).map_err(|_| "invalid_request")?,
        thinking,
    ))
}

impl GeminiApi {
    pub fn prepare(r: &Validated, p: &Profile, files: &[Attachment]) -> Result<Self> {
        let (body, thinking_cap) = payload(r, p, files)?;
        let key = crate::settings::gemini_key()
            .filter(|s| !s.is_empty() && s.bytes().all(|b| b.is_ascii_graphic()))
            .ok_or("gemini_api_key_required")?;
        Ok(Self {
            key,
            url: format!("{ENDPOINT}{}:generateContent", p.model),
            body,
            thinking_cap,
        })
    }
}

impl Provider for GeminiApi {
    fn check(&self, _: &Profile) -> Result<()> {
        Ok(())
    }
    fn send(self, r: &Validated, p: &Profile, _: &[Attachment], stats: &mut Stats) -> Transport {
        #[allow(deprecated)]
        let _ = rustls::crypto::ring::default_provider().install_default();
        let agent: ureq::Agent = ureq::Agent::config_builder()
            .proxy(None)
            .max_redirects(0)
            .timeout_global(Some(Duration::from_millis(p.timeout_ms.into())))
            .build()
            .into();
        let start = Instant::now();
        let response = agent
            .post(&self.url)
            .header("x-goog-api-key", self.key)
            .header("Content-Type", "application/json")
            .send(self.body.as_slice());
        let mut response = match response {
            Ok(r) if r.status().is_success() => r,
            Err(ureq::Error::StatusCode(401 | 403)) => return Transport::AuthenticationFailed,
            Err(ureq::Error::StatusCode(429)) => return Transport::QuotaFailed,
            Err(ureq::Error::StatusCode(_)) | Ok(_) => return Transport::Failed,
            Err(ureq::Error::Timeout(_)) => return Transport::Timeout,
            Err(_) => return Transport::NetworkUnknown,
        };
        let mut bytes = Vec::new();
        if response
            .body_mut()
            .as_reader()
            .take(MAX_RESPONSE + 1)
            .read_to_end(&mut bytes)
            .is_err()
            || bytes.len() as u64 > MAX_RESPONSE
        {
            return Transport::Interrupted;
        }
        let result = parse(&bytes, &p.model, self.thinking_cap, stats);
        if let Transport::Answer(text) = result {
            stats.first_text_ms = Some(start.elapsed().as_millis() as u64);
            normalize(r.request(), &text)
        } else {
            result
        }
    }
}

fn parse(bytes: &[u8], model: &str, thinking_cap: u32, stats: &mut Stats) -> Transport {
    let Ok(v) = serde_json::from_slice::<Value>(bytes) else {
        return Transport::Interrupted;
    };
    let Some(served) = v["modelVersion"].as_str() else {
        return Transport::Interrupted;
    };
    if served != model {
        return Transport::Failed;
    }
    let Some(candidates) = v["candidates"].as_array() else {
        return Transport::Interrupted;
    };
    if candidates.len() != 1 || candidates[0]["finishReason"] != "STOP" {
        return Transport::Interrupted;
    }
    let usage = &v["usageMetadata"];
    let thoughts = match usage["thoughtsTokenCount"].as_u64() {
        Some(n) => n,
        None if usage["promptTokenCount"]
            .as_u64()
            .zip(usage["candidatesTokenCount"].as_u64())
            .and_then(|(p, c)| p.checked_add(c))
            .is_some_and(|sum| Some(sum) == usage["totalTokenCount"].as_u64()) =>
        {
            0
        }
        None => return Transport::Interrupted,
    };
    if thoughts > u64::from(thinking_cap) {
        return Transport::Interrupted;
    }
    let Some(parts) = candidates[0]["content"]["parts"].as_array() else {
        return Transport::Interrupted;
    };
    let mut text = String::new();
    for part in parts {
        if part["thought"].as_bool() == Some(true) {
            continue;
        }
        let Some(t) = part["text"].as_str() else {
            return Transport::Interrupted;
        };
        text.push_str(t);
    }
    if text.trim().is_empty() {
        return Transport::Interrupted;
    }
    stats.model = Some(served.to_owned());
    stats.input_tokens = usage["promptTokenCount"].as_u64();
    stats.output_tokens = usage["candidatesTokenCount"].as_u64();
    stats.reasoning_tokens = Some(thoughts);
    stats.cached_tokens = usage["cachedContentTokenCount"].as_u64();
    Transport::Answer(text.into_bytes())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn validates_model_completion_and_thinking() {
        let response = json!({"modelVersion":"gemini-4-carbon","candidates":[{"finishReason":"STOP","content":{"parts":[{"thought":true,"text":"hidden"},{"text":"A"}]}}],"usageMetadata":{"promptTokenCount":10,"candidatesTokenCount":1,"thoughtsTokenCount":5}});
        let bytes = serde_json::to_vec(&response).unwrap();
        let mut stats = Stats::default();
        assert!(
            matches!(parse(&bytes, "gemini-4-carbon", 5, &mut stats), Transport::Answer(t) if t == b"A")
        );
        assert_eq!(stats.reasoning_tokens, Some(5));
        assert!(matches!(
            parse(&bytes, "gemini-3.5-flash-lite", 5, &mut Stats::default()),
            Transport::Failed
        ));
        assert!(matches!(
            parse(&bytes, "gemini-4-carbon", 4, &mut Stats::default()),
            Transport::Interrupted
        ));
        let mut lite = response.clone();
        lite["modelVersion"] = json!("gemini-3.5-flash-lite");
        lite["usageMetadata"] =
            json!({"promptTokenCount":23,"candidatesTokenCount":7,"totalTokenCount":30});
        assert!(matches!(
            parse(
                &serde_json::to_vec(&lite).unwrap(),
                "gemini-3.5-flash-lite",
                5,
                &mut Stats::default()
            ),
            Transport::Answer(_)
        ));
        lite["usageMetadata"]["totalTokenCount"] = json!(31);
        assert!(matches!(
            parse(
                &serde_json::to_vec(&lite).unwrap(),
                "gemini-3.5-flash-lite",
                5,
                &mut Stats::default()
            ),
            Transport::Interrupted
        ));
        let mut truncated = response;
        truncated["candidates"][0]["finishReason"] = json!("MAX_TOKENS");
        assert!(matches!(
            parse(
                &serde_json::to_vec(&truncated).unwrap(),
                "gemini-4-carbon",
                5,
                &mut Stats::default()
            ),
            Transport::Interrupted
        ));
    }
}
