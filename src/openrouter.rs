use crate::{
    advice::{instruction, normalize},
    attachments::Attachment,
    config::{Profile, Result},
    contract::Validated,
    provider::{Provider, Stats, Transport},
};
use serde_json::{Value, json};
use std::{io::Read, time::Duration};

pub struct OpenRouter {
    endpoint: String,
    key: String,
    body: Vec<u8>,
}

impl OpenRouter {
    pub fn prepare(r: &Validated, p: &Profile, files: &[Attachment]) -> Result<Self> {
        let route = p.route.as_ref().ok_or("missing_route")?;
        if route.endpoint.is_empty() || route.model.as_ref() != Some(&p.model) {
            return Err("external_model_mismatch");
        }
        if !files.is_empty() {
            return Err("external_text_only");
        }
        let mut body = json!({
            "model":p.model, "stream":false,
            "max_tokens":p.answer.max(p.prompt_tokens).saturating_add(4096),
            "messages":[{"role":"system","content":instruction(r.request(),p)},
                {"role":"user","content":serde_json::to_string(r.request()).map_err(|_|"invalid_request")?}]
        });
        if route.provider == "openrouter" {
            body["provider"] = json!({"allow_fallbacks":false,"require_parameters":true});
            if std::env::var_os("AMP_BOUNDED_M4").is_some() {
                if p.model != "minimax/minimax-m4"
                    || body["max_tokens"].as_u64().unwrap_or(u64::MAX) > 6144
                    || body.to_string().len() > 8192
                {
                    return Err("trial_limits_exceeded");
                }
                body["provider"]["max_price"] = json!({"prompt":1,"completion":4,"request":0});
            }
            body["reasoning"] = json!({"effort":p.effort,"exclude":true});
        } else {
            body["reasoning_effort"] = json!(p.effort);
        }
        let body = serde_json::to_vec(&body).map_err(|_| "invalid_request")?;
        Ok(Self {
            endpoint: route.endpoint.clone(),
            key: route.key.clone(),
            body,
        })
    }
}

fn answer<'a>(value: &'a Value, model: &str, stats: &mut Stats) -> Option<&'a str> {
    let usage = &value["usage"];
    stats.input_tokens = usage["prompt_tokens"].as_u64();
    stats.output_tokens = usage["completion_tokens"].as_u64();
    stats.reasoning_tokens = usage["completion_tokens_details"]["reasoning_tokens"].as_u64();
    stats.cached_tokens = usage["prompt_tokens_details"]["cached_tokens"].as_u64();
    let served = value["model"].as_str()?;
    if served != model {
        return None;
    }
    stats.model = Some(served.to_owned());
    let choice = &value["choices"][0];
    if choice["finish_reason"] != "stop" || !value["error"].is_null() {
        return None;
    }
    choice["message"]["content"].as_str()
}

impl Provider for OpenRouter {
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
        let mut response = match agent
            .post(&self.endpoint)
            .header("Authorization", format!("Bearer {}", self.key))
            .header("Content-Type", "application/json")
            .send(self.body.as_slice())
        {
            Ok(res) if res.status().is_success() => res,
            Err(ureq::Error::Timeout(_)) => return Transport::Timeout,
            Err(ureq::Error::StatusCode(401)) => return Transport::AuthenticationFailed,
            Err(ureq::Error::StatusCode(_)) | Ok(_) => return Transport::Failed,
            Err(_) => return Transport::NetworkUnknown,
        };
        let Ok(value) = serde_json::from_reader::<_, Value>(
            response.body_mut().as_reader().take(2 * 1024 * 1024),
        ) else {
            return Transport::Interrupted;
        };
        if self.endpoint == "https://openrouter.ai/api/v1/chat/completions" {
            stats.confirmed_usd = value["usage"]["cost"]
                .as_f64()
                .filter(|v| v.is_finite() && *v >= 0.);
        }
        match answer(&value, &p.model, stats) {
            Some(text) => normalize(r.request(), text.as_bytes()),
            None => Transport::Interrupted,
        }
    }
}

#[test]
fn only_complete_matching_external_answers() {
    let mut stats = Stats::default();
    let model = "minimax/minimax-m4";
    let mut v = json!({"model":model,"choices":[{"finish_reason":"stop","message":{"content":"ok","reasoning":"private"}}],"usage":{"completion_tokens":15}});
    assert_eq!(answer(&v, model, &mut stats), Some("ok"));
    assert_eq!(stats.output_tokens, Some(15));
    assert_eq!(answer(&v, "other/model", &mut stats), None);
    v["choices"][0]["finish_reason"] = json!("length");
    assert_eq!(answer(&v, model, &mut stats), None);
}
