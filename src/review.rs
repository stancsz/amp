//! Local-only binding between a review and the bytes used for one dispatch.
use crate::{
    attachments::Attachment,
    config::{Profile, Result},
    contract::Validated,
};
use sha2::{Digest, Sha256};
use std::{fs::OpenOptions, io::Write};

pub fn fingerprint(
    request: &Validated,
    profile: &Profile,
    files: &[Attachment],
    provider: Option<&str>,
) -> Result<String> {
    let mut hash = Sha256::new();
    hash.update(b"amp-review-v2\0");
    // Length framing preserves boundaries even for consecutive text files.
    let mut part = |bytes: &[u8]| {
        hash.update((bytes.len() as u64).to_be_bytes());
        hash.update(bytes);
    };
    part(&serde_json::to_vec(&(request.request(), profile)).map_err(|_| "invalid_review")?);
    part(
        std::env::var("AMP_SOURCE_REVISION")
            .unwrap_or_default()
            .as_bytes(),
    );
    part(provider.unwrap_or_default().as_bytes());
    if let Some(route) = &profile.route {
        if route.provider == "openai-api" {
            part(
                crate::settings::api_key()?
                    .ok_or("openai_api_key_required")?
                    .as_bytes(),
            );
        }
        part(route.provider.as_bytes());
        part(route.endpoint.as_bytes());
        #[cfg(feature = "openrouter")]
        part(route.key.as_bytes());
        if route.provider == "antigravity-cli" {
            part(
                &serde_json::to_vec(&(route.max_input_tokens, route.max_output_tokens))
                    .map_err(|_| "invalid_review")?,
            );
        }
    }
    for file in files {
        part(&file.source_sha256);
        part(&serde_json::to_vec(&file.info).map_err(|_| "invalid_review")?);
        part(&file.data);
    }
    Ok(format!("{:x}", hash.finalize()))
}

pub fn codex_model_supported(model: &str) -> bool {
    matches!(
        model,
        "gpt-6.2-sol" | "gpt-6.3-astra" | "gpt-6.2-astra" | "gpt-6-luna"
    )
}

// Never truncate or reuse an existing marker, even an empty or torn one.
pub fn claim(path: &str, receipt: &str) -> Result<()> {
    let mut opts = OpenOptions::new();
    opts.write(true).create_new(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        opts.mode(0o600);
    }
    let mut file = opts.open(path).map_err(|e| match e.kind() {
        std::io::ErrorKind::AlreadyExists => "consultation_spent",
        _ => "marker_unavailable",
    })?;
    writeln!(file, "{receipt}")
        .and_then(|_| file.sync_all())
        .map_err(|_| "marker_write_failed")?;
    #[cfg(unix)]
    {
        let parent = std::path::Path::new(path)
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or(std::path::Path::new("."));
        std::fs::File::open(parent)
            .and_then(|dir| dir.sync_all())
            .map_err(|_| "marker_write_failed")?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::codex_model_supported;

    #[test]
    fn reviewed_codex_allows_explicit_research_models_only() {
        assert!(codex_model_supported("gpt-6.3-astra"));
        assert!(codex_model_supported("gpt-6.2-astra"));
        assert!(codex_model_supported("gpt-6-luna"));
        assert!(!codex_model_supported("fake"));
        assert!(!codex_model_supported("qwen3.5:4b"));
    }
}
