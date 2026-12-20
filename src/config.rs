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

#[derive(Serialize, Deserialize)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Profile {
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
    if let Some(v) = setting(flags, op, "model")? {
        p.model = v
    }
    if let Some(v) = setting(flags, op, "effort")? {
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
    if !matches!(
        p.model.as_str(),
        "gpt-6.3-astra"
            | "gpt-6.2-astra"
            | "gpt-6-luna"
            | "qwen3.5:4b"
            | "gemma4:e4b"
            | "nemotron-3.5-bolt:e4b"
            | "fake"
    ) {
        return Err("unsupported_model");
    }
    if setting(flags, op, "hard-tokens")?.is_some() {
        return Err("unsupported_hard_limit");
    }
    Ok(p)
}
