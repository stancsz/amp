use serde::{Deserialize, Serialize};
use std::collections::HashSet;

#[derive(Serialize, Deserialize, Clone, Copy)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
#[serde(rename_all = "lowercase")]
pub enum Operation {
    Decide,
    Improve,
    Ask,
    Prompt,
}

#[derive(Serialize, Deserialize)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct OptionItem {
    pub id: String,
    pub text: String,
}

#[derive(Serialize, Deserialize)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Decision {
    #[cfg_attr(test, schemars(length(min = 2)))]
    pub options: Vec<OptionItem>,
    #[serde(default)]
    pub why: bool,
}

macro_rules! payload {
    ($name:ident,$field:ident) => {
        #[derive(Serialize, Deserialize)]
        #[cfg_attr(test, derive(schemars::JsonSchema))]
        #[serde(deny_unknown_fields)]
        pub struct $name {
            pub $field: String,
        }
    };
}
payload!(Edit, draft);
#[derive(Serialize, Deserialize)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Question {}
payload!(Brief, task);

// Expand complete variants instead of flattening maps, so unknown and duplicate keys fail.
macro_rules! requests {
    ($($op:ident : $payload:ident),+) => {
        #[derive(Serialize, Deserialize)]
        #[cfg_attr(test, derive(schemars::JsonSchema))]
        #[serde(tag = "operation", rename_all = "lowercase", deny_unknown_fields)]
        pub enum Request {
            $(
                $op {
                    #[cfg_attr(test, schemars(range(min = 1, max = 1)))]
                    schema_version: u8,
                    goal: String,
                    #[serde(default)]
                    evidence: Vec<String>,
                    #[serde(default)]
                    constraints: Vec<String>,
                    payload: $payload,
                },
            )+
        }

        impl Request {
            pub fn op(&self) -> Operation {
                match self { $(Self::$op { .. } => Operation::$op,)+ }
            }

            pub fn validate(self) -> Result<Validated, &'static str> {
                match &self {
                    $(Self::$op { schema_version, goal, evidence, constraints, .. } => {
                        if *schema_version != 1 {
                            return Err("unsupported_version");
                        }
                        if blank(goal) || evidence.iter().chain(constraints).any(|s| blank(s)) {
                            return Err("invalid_content");
                        }
                    },)+
                }
                if !self.valid_payload() {
                    return Err("invalid_payload");
                }
                Ok(Validated(self))
            }
        }
    };
}
requests!(Decide:Decision,Improve:Edit,Ask:Question,Prompt:Brief);
impl Request {
    /// Counts only, with size measured as compact serialized UTF-8 JSON.
    pub fn metrics(&self, attachment_count: usize) -> Result<RequestMetrics, &'static str> {
        let (evidence, constraints) = match self {
            Self::Decide {
                evidence,
                constraints,
                ..
            }
            | Self::Improve {
                evidence,
                constraints,
                ..
            }
            | Self::Ask {
                evidence,
                constraints,
                ..
            }
            | Self::Prompt {
                evidence,
                constraints,
                ..
            } => (evidence, constraints),
        };
        Ok(RequestMetrics {
            evidence_count: evidence.len(),
            constraints_count: constraints.len(),
            attachment_count,
            request_size_bytes: serde_json::to_vec(self)
                .map_err(|_| "invalid_request")?
                .len(),
        })
    }

    fn valid_payload(&self) -> bool {
        match self {
            Self::Decide { payload, .. } => {
                let mut ids = HashSet::new();
                let mut descriptions = HashSet::new();
                payload.options.len() >= 2
                    && payload.options.iter().all(|o| {
                        !blank(&o.text)
                            && descriptions.insert(o.text.trim())
                            && !o.id.is_empty()
                            && o.id.len() <= 64
                            && o.id
                                .bytes()
                                .all(|b| b.is_ascii_alphanumeric() || b"_-".contains(&b))
                            && !matches!(
                                o.id.as_str(),
                                "OTHER" | "INSUFFICIENT" | "PASS" | "ABSTAIN"
                            )
                            && ids.insert(&o.id)
                    })
            }
            Self::Improve { payload, .. } => !blank(&payload.draft),
            Self::Ask { .. } => true,
            Self::Prompt { payload, .. } => !blank(&payload.task),
        }
    }
}
pub struct Validated(Request);
impl Validated {
    pub fn request(&self) -> &Request {
        &self.0
    }
}
fn blank(s: &str) -> bool {
    s.trim().is_empty() || s.contains('\0')
}

#[derive(Serialize, Deserialize)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
#[serde(tag = "type", rename_all = "snake_case", deny_unknown_fields)]
pub enum Contribution {
    Selection {
        option_id: String,
        #[serde(skip_serializing_if = "Option::is_none")]
        why: Option<String>,
    },
    Correction {
        text: String,
    },
    Pass {},
    Insight {
        text: String,
    },
    Brief {
        text: String,
    },
}
impl Contribution {
    pub fn valid_for(&self, r: &Request) -> bool {
        match (self, r) {
            (Self::Selection { option_id, why }, Request::Decide { payload, .. }) => {
                payload.options.iter().any(|o| &o.id == option_id)
                    && why.is_some() == payload.why
                    && why.as_ref().is_none_or(|s| !blank(s))
            }
            (Self::Correction { text }, Request::Improve { .. })
            | (Self::Insight { text }, Request::Ask { .. })
            | (Self::Brief { text }, Request::Prompt { .. }) => !blank(text),
            (Self::Pass {}, Request::Improve { .. }) => true,
            _ => false,
        }
    }
}

#[derive(Serialize)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
#[serde(tag = "status", rename_all = "snake_case")]
pub enum Outcome {
    Completed { contribution: Contribution },
    Insufficient {},
    Abstained {},
    Rejected { code: &'static str },
    Incomplete { code: &'static str },
    Uncertain { code: &'static str },
    Failed { code: &'static str },
}

#[derive(Serialize)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
pub struct RequestMetrics {
    pub evidence_count: usize,
    pub constraints_count: usize,
    pub attachment_count: usize,
    pub request_size_bytes: usize,
}

impl Outcome {
    pub fn status(&self) -> (&'static str, u8) {
        match self {
            Self::Completed { .. } => ("completed", 0),
            Self::Insufficient {} => ("insufficient", 2),
            Self::Abstained {} => ("abstained", 3),
            Self::Rejected { .. } => ("rejected", 4),
            Self::Failed { .. } => ("failed", 5),
            Self::Incomplete { .. } => ("incomplete", 6),
            Self::Uncertain { .. } => ("uncertain", 7),
        }
    }
}

#[derive(Serialize)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
pub struct Receipt<'a> {
    #[cfg_attr(test, schemars(range(min = 1, max = 1)))]
    pub schema_version: u8,
    pub receipt_id: &'a str,
    pub binary_version: &'static str,
    pub operation: Option<Operation>,
    pub provider: Option<&'static str>,
    pub synthetic: bool,
    pub profile: Option<&'a crate::config::Profile>,
    pub served_model: Option<&'a str>,
    #[serde(skip_serializing_if = "<[crate::attachments::Info]>::is_empty")]
    pub attachments: &'a [crate::attachments::Info],
    #[serde(skip_serializing_if = "Option::is_none")]
    pub request_metrics: Option<RequestMetrics>,
    #[cfg_attr(test, schemars(range(max = 1)))]
    pub dispatch_count: u8,
    pub outcome: &'static str,
    pub modality: &'static str,
    pub elapsed_ms: u64,
    pub first_text_ms: Option<u64>,
    pub input_tokens: Option<u64>,
    pub output_tokens: Option<u64>,
    pub reasoning_tokens: Option<u64>,
    pub cached_tokens: Option<u64>,
    pub estimated_usd: Option<f64>,
    pub confirmed_usd: Option<f64>,
    pub subscription_units: Option<u64>,
}

#[derive(Serialize)]
#[cfg_attr(test, derive(schemars::JsonSchema))]
pub struct Response<'a> {
    #[cfg_attr(test, schemars(range(min = 1, max = 1)))]
    pub schema_version: u8,
    pub request_id: &'a str,
    pub receipt_id: &'a str,
    pub operation: Option<Operation>,
    #[serde(flatten)]
    pub outcome: Outcome,
    pub receipt: Receipt<'a>,
    pub receipt_write_failed: bool,
}

#[cfg(test)]
mod metrics_tests {
    use super::*;

    #[test]
    fn counts_without_recording_content() {
        let request: Request = serde_json::from_str(
            r#"{"schema_version":1,"operation":"ask","goal":"café","evidence":["one","two"],"constraints":["limit"],"payload":{}}"#,
        )
        .unwrap();
        let metrics = request.metrics(3).unwrap();
        assert_eq!(metrics.evidence_count, 2);
        assert_eq!(metrics.constraints_count, 1);
        assert_eq!(metrics.attachment_count, 3);
        assert_eq!(
            metrics.request_size_bytes,
            serde_json::to_vec(&request).unwrap().len()
        );
        let value = serde_json::to_value(metrics).unwrap();
        assert_eq!(value.as_object().unwrap().len(), 4);
        assert!(!value.to_string().contains("café"));
    }
}
