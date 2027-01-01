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
    provider: &str,
) -> Result<String> {
    let mut hash = Sha256::new();
    hash.update(b"amp-review-v3\0");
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
    part(provider.as_bytes());
    if provider == "openai-api" {
        part(
            crate::settings::api_key()?
                .ok_or("openai_api_key_required")?
                .as_bytes(),
        );
    }
    for file in files {
        part(&file.source_sha256);
        part(&serde_json::to_vec(&file.info).map_err(|_| "invalid_review")?);
        part(&file.data);
    }
    Ok(format!("{:x}", hash.finalize()))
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
