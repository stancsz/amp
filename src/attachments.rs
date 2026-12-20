//! Explicit local files only. No paths in wire requests, receipts or errors.
use crate::config::Result;
use image::{ImageFormat, ImageReader, Limits};
use serde::Serialize;
use sha2::{Digest, Sha256};
use std::{
    fs,
    io::{Cursor, Read},
    path::Path,
};

const MIB: usize = 1024 * 1024;
pub struct Attachment {
    pub source_sha256: [u8; 32],
    pub info: Info,
    pub data: Vec<u8>,
}
#[derive(Clone, Serialize)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
#[serde(tag = "kind", rename_all = "lowercase")]
pub enum Info {
    Image {
        width: u32,
        height: u32,
    },
    Audio {
        sample_rate: u32,
        channels: u16,
        frames: u32,
    },
    Text {
        bytes: usize,
    },
}
fn picture(bytes: &[u8], format: ImageFormat) -> Result<Attachment> {
    if image::guess_format(bytes).ok() != Some(format) {
        return Err("invalid_image");
    }
    let mut reader = ImageReader::with_format(Cursor::new(bytes), format);
    let mut limits = Limits::default();
    limits.max_image_width = Some(4096);
    limits.max_image_height = Some(4096);
    limits.max_alloc = Some(96 * MIB as u64);
    reader.limits(limits);
    let mut decoder = reader.into_decoder().map_err(|_| "invalid_image")?;
    use image::ImageDecoder;
    let (width, height) = decoder.dimensions();
    if width == 0 || height == 0 || u64::from(width) * u64::from(height) > 8_000_000 {
        return Err("image_dimensions");
    }
    let orientation = decoder.orientation().map_err(|_| "invalid_image")?;
    let mut image = image::DynamicImage::from_decoder(decoder).map_err(|_| "invalid_image")?;
    image.apply_orientation(orientation);
    // Strip metadata, preserve aspect ratio and never upscale.
    if width.max(height) > 1280 {
        image = image.resize(1280, 1280, image::imageops::FilterType::Triangle)
    }
    let mut out = Cursor::new(Vec::new());
    image
        .to_rgba8()
        .write_to(&mut out, ImageFormat::Png)
        .map_err(|_| "invalid_image")?;
    Ok(Attachment {
        source_sha256: Sha256::digest(bytes).into(),
        info: Info::Image {
            width: image.width(),
            height: image.height(),
        },
        data: out.into_inner(),
    })
}
fn audio(bytes: &[u8]) -> Result<Attachment> {
    let bad = "invalid_wav";
    if bytes.len() < 44
        || u32::from_le_bytes(bytes[4..8].try_into().unwrap()) as usize != bytes.len() - 8
    {
        return Err(bad);
    }
    let mut wav = hound::WavReader::new(Cursor::new(bytes)).map_err(|_| bad)?;
    let spec = wav.spec();
    let frames = wav.duration();
    if spec.sample_format != hound::SampleFormat::Int
        || spec.bits_per_sample != 16
        || !(1..=2).contains(&spec.channels)
        || !(8000..=48000).contains(&spec.sample_rate)
        || frames == 0
        || frames > 15 * spec.sample_rate
    {
        return Err("unsupported_wav");
    }
    let mut out = Cursor::new(Vec::new());
    {
        let mut writer = hound::WavWriter::new(&mut out, spec).map_err(|_| bad)?;
        for sample in wav.samples::<i16>() {
            writer
                .write_sample(sample.map_err(|_| bad)?)
                .map_err(|_| bad)?;
        }
        writer.finalize().map_err(|_| bad)?;
    }
    Ok(Attachment {
        source_sha256: Sha256::digest(bytes).into(),
        info: Info::Audio {
            sample_rate: spec.sample_rate,
            channels: spec.channels,
            frames,
        },
        data: out.into_inner(),
    })
}
pub fn load(paths: &[String]) -> Result<Vec<Attachment>> {
    if paths.len() > 4 {
        return Err("too_many_attachments");
    }
    let mut result = Vec::new();
    let mut budget = 8 * MIB;
    let mut text_budget: usize = 64 * 1024;
    let mut seconds_left = 15_000u64;
    for file in paths {
        if file.contains("://") || file.starts_with("//") || file.starts_with(r"\\") || file == "-"
        {
            return Err("local_file_required");
        }
        let path = Path::new(file);
        if matches!(
            path.file_name()
                .and_then(|n| n.to_str())
                .unwrap_or("")
                .to_ascii_lowercase()
                .as_str(),
            "auth.json" | "credentials.json" | "secrets.json" | "secrets.toml" | "credentials.toml"
        ) {
            return Err("sensitive_attachment");
        }
        let meta = fs::symlink_metadata(path).map_err(|_| "attachment_unavailable")?;
        if !meta.is_file() {
            return Err("local_file_required");
        }
        if meta.len() > 8 * MIB as u64 {
            return Err("attachment_too_large");
        }
        let mut data = Vec::new();
        fs::File::open(path)
            .and_then(|f| f.take((8 * MIB + 1) as u64).read_to_end(&mut data))
            .map_err(|_| "attachment_unavailable")?;
        if data.is_empty() || data.len() > 8 * MIB {
            return Err("invalid_attachment_size");
        }
        let part = match path
            .extension()
            .and_then(|e| e.to_str())
            .unwrap_or("")
            .to_ascii_lowercase()
            .as_str()
        {
            "png" => picture(&data, ImageFormat::Png)?,
            "jpg" | "jpeg" => picture(&data, ImageFormat::Jpeg)?,
            "wav" => audio(&data)?,
            "txt" | "md" | "rs" | "py" | "js" | "jsx" | "ts" | "tsx" | "json" | "toml" | "csv"
            | "yaml" | "yml" | "css" | "html" | "go" | "java" | "c" | "cpp" | "h" | "sh"
            | "ps1" | "sql" => {
                text_budget = text_budget
                    .checked_sub(data.len())
                    .ok_or("text_too_large")?;
                let text = std::str::from_utf8(&data).map_err(|_| "invalid_text")?;
                if text.trim().is_empty()
                    || text
                        .chars()
                        .any(|c| c.is_control() && !matches!(c, '\t' | '\n' | '\r'))
                {
                    return Err("invalid_text");
                }
                Attachment {
                    source_sha256: Sha256::digest(&data).into(),
                    info: Info::Text { bytes: data.len() },
                    data,
                }
            }
            _ => return Err("unsupported_attachment"),
        };
        if let Info::Audio {
            sample_rate,
            frames,
            ..
        } = part.info
        {
            seconds_left = seconds_left
                .checked_sub((u64::from(frames) * 1000).div_ceil(u64::from(sample_rate)))
                .ok_or("audio_too_long")?;
        }
        budget = budget
            .checked_sub(part.data.len())
            .ok_or("attachment_too_large")?;
        result.push(part);
    }
    Ok(result)
}
