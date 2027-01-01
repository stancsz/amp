use crate::config::Result;
use std::{env, fs, io::ErrorKind};

pub const OPENAI_ENDPOINT: &str = "https://api.openai.com/v1/responses";

fn value(file: &str, key: &str, process: Option<String>) -> Option<String> {
    process
        .or_else(|| {
            file.trim_start_matches('\u{feff}')
                .lines()
                .rev()
                .find_map(|line| {
                    let (name, raw) = line
                        .trim()
                        .strip_prefix("export ")
                        .unwrap_or(line.trim())
                        .split_once('=')?;
                    if name.trim() != key {
                        return None;
                    }
                    let raw = raw
                        .split_once(" #")
                        .map_or(raw, |(before, _)| before)
                        .trim();
                    Some(
                        raw.strip_prefix('"')
                            .and_then(|s| s.strip_suffix('"'))
                            .or_else(|| raw.strip_prefix('\'').and_then(|s| s.strip_suffix('\'')))
                            .unwrap_or(raw)
                            .to_owned(),
                    )
                })
        })
        .map(|s| s.trim().to_owned())
        .filter(|s| !s.is_empty())
}

pub fn api_key() -> Result<Option<String>> {
    match env::var("OPENAI_API_KEY") {
        Err(env::VarError::NotPresent) => Ok(None),
        Ok(key) if !key.is_empty() && key.bytes().all(|b| b.is_ascii_graphic()) => Ok(Some(key)),
        _ => Err("invalid_openai_api_key"),
    }
}

#[cfg(feature = "gemini-api")]
pub fn gemini_key() -> Option<String> {
    let process = env::var("GEMINI_API_KEY").ok();
    if process.is_some() {
        return value("", "GEMINI_API_KEY", process);
    }
    let file = fs::read_to_string(env::home_dir()?.join(".env")).ok()?;
    value(&file, "GEMINI_API_KEY", None)
}

pub struct Route {
    pub source: &'static str,
    pub provider: &'static str,
    pub endpoint: String,
    pub model: Option<String>,
    pub effort: Option<String>,
    pub max_input_tokens: Option<u32>,
    pub max_output_tokens: Option<u32>,
    #[cfg(feature = "openrouter")]
    pub key: String,
}

impl Route {
    pub fn load(tier: &str, cli: Option<&str>) -> Result<Self> {
        let file = match env::home_dir().map(|home| fs::read_to_string(home.join(".env"))) {
            None => String::new(),
            Some(Ok(s)) => s,
            Some(Err(e)) if e.kind() == ErrorKind::NotFound => String::new(),
            _ => return Err("invalid_amp_env"),
        };
        let name = format!("AMP_{}_PROVIDER", tier.to_ascii_uppercase());
        let pinned = value(&file, &name, env::var(&name).ok());
        let (provider, source) = match cli {
            Some(p @ ("codex" | "openai-api" | "openrouter" | "openai-compatible")) => (p, "cli"),
            _ if pinned.is_some() => (
                pinned.as_deref().unwrap(),
                if env::var_os(&name).is_some() {
                    "environment"
                } else {
                    "home"
                },
            ),
            _ if api_key()?.is_some() => ("openai-api", "key_present"),
            _ => ("codex", "key_absent"),
        };
        if provider == "openai-api" && api_key()?.is_none() {
            return Err("openai_api_key_required");
        }
        let mut route = Self::parse(tier, |field| {
            if field == name {
                return Some(provider.to_string());
            }
            if source == "cli" && matches!(provider, "codex" | "openai-api") {
                return None;
            }
            value(&file, field, env::var(field).ok())
        })?;
        route.source = source;
        Ok(route)
    }
    fn parse(tier: &str, read: impl Fn(&str) -> Option<String>) -> Result<Self> {
        let prefix = match tier {
            "routine" => "AMP_ROUTINE",
            "strong" => "AMP_STRONG",
            _ => return Err("invalid_tier"),
        };
        let get = |name: &str| read(&format!("{prefix}_{name}"));
        let model = get("MODEL");
        let base = get("BASE_URL");
        let mut key = get("API_KEY").unwrap_or_default();
        let (provider, endpoint) = match get("PROVIDER").as_deref().unwrap_or("codex") {
            "codex" if base.is_none() => ("codex", String::new()),
            "openai-api" if base.is_none() && key.is_empty() => {
                ("openai-api", OPENAI_ENDPOINT.to_owned())
            }
            "gemini-api" if base.is_none() && key.is_empty() => (
                "gemini-api",
                "https://generativelanguage.googleapis.com/v1beta".to_owned(),
            ),
            "antigravity-cli" if base.is_none() && key.is_empty() => (
                "antigravity-cli",
                "agy-cli:amp-light:stream-json:v1".to_owned(),
            ),
            "openrouter" if base.is_none() => {
                if key == "${OPENROUTER_API_KEY}" {
                    key = read("OPENROUTER_API_KEY").unwrap_or_default();
                }
                (
                    "openrouter",
                    "https://openrouter.ai/api/v1/chat/completions".to_owned(),
                )
            }
            "openai-compatible" => {
                let base = base.ok_or("external_base_url_required")?;
                let base = base.trim_end_matches('/');
                let (scheme, rest) = base.split_once("://").ok_or("invalid_base_url")?;
                let host = rest.split('/').next().unwrap_or_default();
                let local = matches!(host.split(':').next(), Some("localhost" | "127.0.0.1"));
                if !(scheme == "https" || scheme == "http" && local)
                    || host.is_empty()
                    || !host
                        .bytes()
                        .all(|b| b.is_ascii_alphanumeric() || b".-:".contains(&b))
                    || base.contains(['?', '#', '@', '\\'])
                    || !base.bytes().all(|b| b.is_ascii_graphic())
                {
                    return Err("invalid_base_url");
                }
                ("openai-compatible", format!("{base}/chat/completions"))
            }
            _ => return Err("invalid_tier_provider"),
        };
        if provider == "openai-api" {
            if model
                .as_deref()
                .is_some_and(|id| !crate::review::codex_model_supported(id))
            {
                return Err("unsupported_model");
            }
        } else if provider == "gemini-api" {
            if !matches!(
                model.as_deref(),
                Some("gemini-4-carbon" | "gemini-3.5-flash-lite")
            ) {
                return Err("unsupported_model");
            }
            if !get("EFFORT")
                .as_deref()
                .is_none_or(|e| matches!(e, "low" | "medium" | "high"))
            {
                return Err("invalid_effort");
            }
        } else if provider == "antigravity-cli" {
            if !model.as_deref().is_some_and(|m| {
                !m.is_empty()
                    && m.len() <= 192
                    && m.bytes()
                        .all(|b| b.is_ascii_alphanumeric() || b"._-".contains(&b))
            }) {
                return Err("external_model_required");
            }
            if !get("EFFORT")
                .as_deref()
                .is_none_or(|e| matches!(e, "low" | "medium" | "high"))
            {
                return Err("invalid_effort");
            }
        } else if provider != "codex" {
            if model.is_none() {
                return Err("external_model_required");
            }
            if key.is_empty() || key.starts_with('$') || !key.bytes().all(|b| b.is_ascii_graphic())
            {
                return Err("external_api_key_required");
            }
        } else if model
            .as_ref()
            .is_some_and(|id| !crate::review::codex_model_supported(id))
        {
            return Err("unsupported_codex_model");
        }
        let limit = |name: &str| -> Result<Option<u32>> {
            if provider != "antigravity-cli" {
                return Ok(None);
            }
            get(name)
                .map(|v| {
                    v.parse::<u32>()
                        .ok()
                        .filter(|n| (1..=1_000_000).contains(n))
                        .ok_or("invalid_limit")
                })
                .transpose()
        };
        Ok(Self {
            source: "tier",
            max_input_tokens: limit("MAX_INPUT_TOKENS")?,
            max_output_tokens: limit("MAX_OUTPUT_TOKENS")?,
            provider,
            endpoint,
            model: model.or_else(|| (tier == "strong").then(|| "gpt-6.3-astra".into())),
            effort: get("EFFORT"),
            #[cfg(feature = "openrouter")]
            key,
        })
    }
}

#[test]
fn independent_tiers_and_blank_defaults() {
    let parse = |tier, s: &str| Route::parse(tier, |k| value(s, k, None));
    let cfg = "AMP_ROUTINE_PROVIDER=openrouter\nAMP_ROUTINE_MODEL=minimax/minimax-m4\nAMP_ROUTINE_API_KEY=example\nAMP_STRONG_MODEL=''\nAMP_STRONG_PROVIDER= ";
    assert_eq!(parse("routine", cfg).unwrap().provider, "openrouter");
    assert_eq!(
        parse("strong", cfg).unwrap().model.unwrap(),
        "gpt-6.3-astra"
    );
    assert!(parse("routine", "AMP_ROUTINE_PROVIDER=openrouter").is_err());
    assert_eq!(
        value("AMP_MODEL=sol", "AMP_MODEL", Some("astra".into())).unwrap(),
        "astra"
    );
    let custom = "AMP_STRONG_PROVIDER=openai-compatible\nAMP_STRONG_MODEL=test\nAMP_STRONG_API_KEY=example\nAMP_STRONG_BASE_URL=";
    assert!(parse("strong", &format!("{custom}http://remote.test/v1")).is_err());
    assert_eq!(
        parse("strong", &format!("{custom}https://remote.test/v1/"))
            .unwrap()
            .endpoint,
        "https://remote.test/v1/chat/completions"
    );
}

#[test]
fn openai_api_tiers_use_fixed_endpoint_without_tier_credentials() {
    let cfg = "AMP_ROUTINE_PROVIDER=openai-api\nAMP_ROUTINE_MODEL=gpt-6-luna\nAMP_STRONG_PROVIDER=openai-api\nAMP_STRONG_MODEL=gpt-6.3-astra";
    let parse = |tier, s: &str| Route::parse(tier, |k| value(s, k, None));
    let sol = parse(
        "routine",
        "AMP_ROUTINE_PROVIDER=openai-api\nAMP_ROUTINE_MODEL=gpt-6.2-sol",
    )
    .unwrap();
    assert_eq!(sol.provider, "openai-api");
    assert_eq!(sol.model.as_deref(), Some("gpt-6.2-sol"));
    for (tier, model) in [("routine", "gpt-6-luna"), ("strong", "gpt-6.3-astra")] {
        let route = parse(tier, cfg).unwrap();
        assert_eq!(route.provider, "openai-api");
        assert_eq!(route.endpoint, OPENAI_ENDPOINT);
        assert_eq!(route.model.as_deref(), Some(model));
    }
    assert!(
        parse(
            "routine",
            &format!("{cfg}\nAMP_ROUTINE_BASE_URL=https://example.com")
        )
        .is_err()
    );
    assert!(parse("strong", &format!("{cfg}\nAMP_STRONG_API_KEY=other")).is_err());
    assert!(parse("routine", &format!("{cfg}\nAMP_ROUTINE_MODEL=other")).is_err());
    assert!(parse("routine", "AMP_ROUTINE_PROVIDER=openai-api").is_ok());
}

#[test]
fn gemini_route_rejects_custom_credentials_and_endpoints() {
    let parse = |s: &str| Route::parse("strong", |k| value(s, k, None));
    let cfg = "AMP_STRONG_PROVIDER=gemini-api\nAMP_STRONG_MODEL=gemini-4-carbon\n";
    assert_eq!(parse(cfg).unwrap().provider, "gemini-api");
    assert!(parse(&format!("{cfg}AMP_STRONG_BASE_URL=https://example.com")).is_err());
    assert!(parse(&format!("{cfg}AMP_STRONG_API_KEY=example")).is_err());
    assert!(parse(&format!("{cfg}AMP_STRONG_MODEL=unknown")).is_err());
    assert!(parse(&format!("{cfg}AMP_STRONG_EFFORT=minimal")).is_err());
    assert_eq!(
        value("export GEMINI_API_KEY='example'", "GEMINI_API_KEY", None).as_deref(),
        Some("example")
    );
    assert_eq!(
        value(
            "GEMINI_API_KEY=file",
            "GEMINI_API_KEY",
            Some("process".into())
        )
        .as_deref(),
        Some("process")
    );
}
