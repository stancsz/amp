use crate::config::Result;
use std::{env, fs, io::ErrorKind};

pub fn api_key() -> Result<Option<String>> {
    match env::var("OPENAI_API_KEY") {
        Err(env::VarError::NotPresent) => Ok(None),
        Ok(key) if !key.is_empty() && key.bytes().all(|b| b.is_ascii_graphic()) => Ok(Some(key)),
        _ => Err("invalid_openai_api_key"),
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Route {
    Api,
    Codex,
    Fake,
}

fn retired(key: &str) -> bool {
    let key = key.to_ascii_uppercase();
    key.starts_with("AMP_ROUTINE_")
        || key.starts_with("AMP_STRONG_")
        || key.starts_with("BABY_ASTRA_")
        || matches!(
            key.as_str(),
            "AMP_PROVIDER"
                | "AMP_MODEL"
                | "AMP_TIER"
                | "AMP_BASE_URL"
                | "AMP_ENDPOINT"
                | "OPENAI_BASE_URL"
                | "OPENAI_API_BASE"
                | "AMP_API_KEY"
        )
}

fn check_settings() -> Result<()> {
    const ERROR: &str = "legacy_provider_settings_remove_overrides_before_consulting";
    if env::vars_os().any(|(name, _)| retired(&name.to_string_lossy())) {
        return Err(ERROR);
    }
    if let Some(home) = env::home_dir() {
        let file = match fs::read_to_string(home.join(".env")) {
            Ok(file) => file,
            Err(e) if e.kind() == ErrorKind::NotFound => return Ok(()),
            _ => return Err("invalid_amp_env"),
        };
        for line in file.trim_start_matches('\u{feff}').lines() {
            let line = line.trim();
            if let Some((key, _)) = line.strip_prefix("export ").unwrap_or(line).split_once('=')
                && retired(key.trim())
            {
                return Err(ERROR);
            }
        }
    }
    Ok(())
}

impl Route {
    pub fn name(self) -> &'static str {
        match self {
            Self::Api => "openai-api",
            Self::Codex => "codex",
            Self::Fake => "fake",
        }
    }

    pub fn select(pin: Option<&str>) -> Result<Self> {
        match pin {
            Some("fake") => return Ok(Self::Fake),
            None | Some("openai-api" | "codex") => (),
            _ => return Err("unsupported_provider_remove_legacy_override"),
        }
        check_settings()?;
        let route = if api_key()?.is_some() {
            Self::Api
        } else {
            Self::Codex
        };
        if pin.is_some_and(|name| name != route.name()) {
            return Err("provider_mismatch");
        }
        Ok(route)
    }

    pub fn authorized(self) -> bool {
        self == Self::Fake || env::var("AMP_AUTHORIZED_PROVIDER").as_deref() == Ok(self.name())
    }
}
