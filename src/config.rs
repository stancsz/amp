use crate::contract::Operation;
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap, env};
pub type Flags = BTreeMap<String, String>;
pub type Result<T> = std::result::Result<T, &'static str>;

#[derive(Serialize, Deserialize)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
#[serde(rename_all = "lowercase")]
pub enum Effort {
    Low,
    Medium,
    High,
}

fn model_default_effort(model: &str) -> Option<Effort> {
    model.starts_with("gemini-").then_some(Effort::Low)
}

#[derive(Serialize, Deserialize)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Profile {
    #[serde(skip)]
    pub route: Option<crate::settings::Route>,
    #[cfg_attr(test, schemars(range(min = 1, max = 1)))]
    pub schema_version: u8,
    pub name: String,
    pub revision: u32,
    pub model: String,
    pub effort: Effort,
    pub context: u32,
    pub answer: u32,
    pub edit_words: u32,
    pub prompt_tokens: u32,
    pub timeout_ms: u32,
}

pub fn setting(flags: &Flags, op: Operation, key: &str) -> Result<Option<String>> {
    if let Some(v) = flags.get(key) {
        return Ok(Some(v.clone()));
    }
    let prefix = match op {
        Operation::Decide => "DECIDE",
        Operation::Improve => "IMPROVE",
        Operation::Ask => "ASK",
        Operation::Prompt => "PROMPT",
    };
    let key = key.to_ascii_uppercase().replace('-', "_");
    for name in [
        format!("BABY_ASTRA_{prefix}_{key}"),
        format!("BABY_ASTRA_{key}"),
    ] {
        if let Some(v) = env::var_os(name) {
            return v.into_string().map(Some).map_err(|_| "invalid_setting");
        }
    }
    Ok(None)
}

pub fn resolve(flags: &Flags, op: Operation) -> Result<Profile> {
    let name = setting(flags, op, "profile")?.unwrap_or_else(|| "default-v1".into());
    let owned;
    let text = match name.as_str() {
        "default-v1" => include_str!("../profiles/default-v1.toml"),
        "compact-v1" => include_str!("../profiles/compact-v1.toml"),
        "full-evidence-v1" => include_str!("../profiles/full-evidence-v1.toml"),
        path if path.ends_with(".toml") => {
            owned = crate::read_input(path, 65536)?;
            std::str::from_utf8(&owned).map_err(|_| "invalid_profile")?
        }
        _ => return Err("unknown_profile"),
    };
    let mut p: Profile = toml::from_str(text).map_err(|_| "invalid_profile")?;
    if p.schema_version != 1
        || p.revision == 0
        || p.name.is_empty()
        || p.name.len() > 48
        || !p
            .name
            .bytes()
            .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'-')
    {
        return Err("invalid_profile");
    }
    if name.ends_with(".toml")
        && matches!(
            p.name.as_str(),
            "default-v1" | "compact-v1" | "full-evidence-v1"
        )
    {
        return Err("reserved_profile");
    }
    let tier = flags.get("tier").map_or("routine", String::as_str);
    if flags.contains_key("tier")
        && flags
            .get("provider")
            .is_some_and(|v| !matches!(v.as_str(), "advisor" | "openrouter" | "openai-compatible"))
    {
        return Err("tier_requires_advisor");
    }
    let automatic = flags
        .get("provider")
        .is_none_or(|v| matches!(v.as_str(), "advisor" | "openrouter" | "openai-compatible"));
    if automatic
        && (flags.contains_key("tier")
            || !flags.contains_key("model")
            || flags.contains_key("provider"))
    {
        p.route = Some(crate::settings::Route::load(tier)?);
    }
    let defaults = p.route.as_ref();
    let external = defaults.is_some_and(|r| r.provider != "codex");
    let requested = setting(flags, op, "model")?;
    if external
        && requested
            .as_ref()
            .is_some_and(|id| Some(id) != defaults.and_then(|r| r.model.as_ref()))
    {
        return Err("external_model_mismatch");
    }
    if let Some(v) = requested.or_else(|| defaults?.model.clone()) {
        p.model = v
    }
    if let Some(effort) = model_default_effort(&p.model) {
        p.effort = effort;
    }
    if let Some(v) = setting(flags, op, "effort")?.or_else(|| defaults?.effort.clone()) {
        p.effort = match v.as_str() {
            "low" => Effort::Low,
            "medium" => Effort::Medium,
            "high" => Effort::High,
            _ => return Err("invalid_effort"),
        }
    }
    macro_rules! number {
        ($field:ident,$key:literal,$max:literal) => {
            if let Some(v) = setting(flags, op, $key)? {
                p.$field = v.parse().map_err(|_| "invalid_setting")?
            }
            if !(1..=$max).contains(&p.$field) {
                return Err("invalid_limit");
            }
        };
    }
    number!(context, "context", 65536);
    number!(answer, "answer", 8192);
    number!(edit_words, "edit-words", 2048);
    number!(prompt_tokens, "prompt-tokens", 8192);
    number!(timeout_ms, "timeout-ms", 120000);
    let builtin = matches!(
        p.model.as_str(),
        "gpt-6.2-sol"
            | "gpt-6.3-astra"
            | "gpt-6.2-astra"
            | "gpt-6-luna"
            | "qwen3.5:4b"
            | "gemma4:e4b"
            | "nemotron-3.5-bolt:e4b"
            | "fake"
    );
    let direct_gemini = flags.get("provider").is_some_and(|v| v == "gemini-api")
        && matches!(
            p.model.as_str(),
            "gemini-4-carbon" | "gemini-3.5-flash-lite"
        );
    if !(builtin
        || direct_gemini
        || (external
            && !p.model.is_empty()
            && p.model.len() <= 192
            && p.model
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"._-:/".contains(&b))))
    {
        return Err("unsupported_model");
    }
    if setting(flags, op, "hard-tokens")?.is_some() {
        return Err("unsupported_hard_limit");
    }
    Ok(p)
}

#[test]
fn gemini_defaults_to_low_effort() {
    assert!(matches!(
        model_default_effort("gemini-4-carbon"),
        Some(Effort::Low)
    ));
    assert!(matches!(
        model_default_effort("gemini-4-neon"),
        Some(Effort::Low)
    ));
    assert!(model_default_effort("gpt-6-luna").is_none());
}
