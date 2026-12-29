use crate::attachments::Attachment;
#[derive(Default)]
pub struct Stats {
    pub confirmed_usd: Option<f64>,
    pub model: Option<String>,
    pub first_text_ms: Option<u64>,
    pub input_tokens: Option<u64>,
    pub output_tokens: Option<u64>,
    pub reasoning_tokens: Option<u64>,
    pub cached_tokens: Option<u64>,
}
use crate::{config::Profile, contract::*};

pub enum Transport {
    Answer(Vec<u8>),
    Insufficient,
    Abstained,
    Interrupted,
    Timeout,
    #[cfg(any(
        feature = "codex",
        feature = "ollama",
        feature = "openai-api",
        feature = "gemini-api",
        feature = "openrouter"
    ))]
    NetworkUnknown,
    #[cfg(any(feature = "openai-api", feature = "gemini-api", feature = "openrouter"))]
    AuthenticationFailed,
    #[cfg(feature = "gemini-api")]
    QuotaFailed,
    Failed,
}
pub trait Provider: Sized {
    fn check(&self, p: &Profile) -> Result<(), &'static str>;
    fn send(
        self,
        request: &Validated,
        p: &Profile,
        files: &[Attachment],
        stats: &mut Stats,
    ) -> Transport;
}
pub struct Fake<'a>(pub &'a str);

impl Provider for Fake<'_> {
    fn check(&self, _: &Profile) -> Result<(), &'static str> {
        match self.0 {
            "ok" | "insufficient" | "abstained" | "interrupted" | "timeout" | "failed"
            | "malformed" | "invented" | "pass" => Ok(()),
            _ => Err("unsupported_fixture"),
        }
    }
    fn send(
        self,
        r: &Validated,
        p: &Profile,
        files: &[Attachment],
        stats: &mut Stats,
    ) -> Transport {
        stats.model = Some("fake".into());
        if files.iter().any(|item| item.data.is_empty()) {
            return Transport::Failed;
        }
        let answer = match self.0 {
            "insufficient" => return Transport::Insufficient,
            "abstained" => return Transport::Abstained,
            "interrupted" => return Transport::Interrupted,
            "timeout" => return Transport::Timeout,
            "failed" => return Transport::Failed,
            "malformed" => return Transport::Answer(b"{".to_vec()),
            "invented" => Contribution::Selection {
                option_id: "?".into(),
                why: None,
            },
            "pass" => Contribution::Pass {},
            _ => match r.request() {
                Request::Decide { payload, .. } => {
                    // Synthetic signal to expose accidental profile fallback in integration tests.
                    let i = if p.context <= 400 && payload.options.len() >= 3 {
                        2
                    } else {
                        0
                    };
                    Contribution::Selection {
                        option_id: payload.options[i].id.clone(),
                        why: payload.why.then(|| "Synthetic selection".into()),
                    }
                }
                Request::Improve { .. } => Contribution::Correction {
                    text: "Synthetic correction".into(),
                },
                Request::Ask { .. } => Contribution::Insight {
                    text: if files.is_empty() {
                        "Synthetic insight".into()
                    } else {
                        format!("Synthetic insight ({} attachments)", files.len())
                    },
                },
                Request::Prompt { .. } => Contribution::Brief {
                    text: "Synthetic brief".into(),
                },
            },
        };
        Transport::Answer(serde_json::to_vec(&answer).expect("serializable contribution"))
    }
}

pub fn execute(
    provider: impl Provider,
    r: Validated,
    p: &Profile,
    files: &[Attachment],
    stats: &mut Stats,
    before_send: impl FnOnce() -> crate::config::Result<()>,
) -> Result<Outcome, &'static str> {
    provider.check(p)?;
    before_send()?;
    Ok(match provider.send(&r, p, files, stats) {
        Transport::Answer(data) => match serde_json::from_slice::<Contribution>(&data) {
            Ok(contribution) if contribution.valid_for(r.request()) => {
                Outcome::Completed { contribution }
            }
            _ => Outcome::Incomplete {
                code: "invalid_contribution",
            },
        },
        Transport::Insufficient => Outcome::Insufficient {},
        Transport::Abstained => Outcome::Abstained {},
        Transport::Interrupted => Outcome::Incomplete {
            code: "interrupted",
        },
        #[cfg(any(
            feature = "codex",
            feature = "ollama",
            feature = "openai-api",
            feature = "gemini-api",
            feature = "openrouter"
        ))]
        Transport::NetworkUnknown => Outcome::Uncertain {
            code: "transport_uncertain",
        },
        Transport::Timeout => Outcome::Uncertain {
            code: "timeout_after_dispatch",
        },
        #[cfg(feature = "gemini-api")]
        Transport::QuotaFailed => Outcome::Failed {
            code: "provider_quota_exceeded",
        },
        Transport::Failed => Outcome::Failed {
            code: "provider_failure",
        },
        #[cfg(any(feature = "openai-api", feature = "gemini-api", feature = "openrouter"))]
        Transport::AuthenticationFailed => Outcome::Failed {
            code: "provider_authentication_failed",
        },
    })
}

#[cfg(all(test, feature = "openai-api"))]
mod api_error_tests {
    use super::*;

    struct AuthenticationFailure;

    impl Provider for AuthenticationFailure {
        fn check(&self, _: &Profile) -> Result<(), &'static str> {
            Ok(())
        }

        fn send(self, _: &Validated, _: &Profile, _: &[Attachment], _: &mut Stats) -> Transport {
            Transport::AuthenticationFailed
        }
    }

    #[test]
    fn api_authentication_failure_has_a_sanitized_receipt_code() {
        let request = crate::parse(
            br#"{"schema_version":1,"operation":"ask","goal":"Read this","payload":{}}"#,
        )
        .unwrap()
        .validate()
        .unwrap();
        let profile = crate::config::resolve(
            &std::collections::BTreeMap::from([("model".into(), "gpt-6-luna".into())]),
            crate::contract::Operation::Ask,
        )
        .unwrap();
        let outcome = execute(
            AuthenticationFailure,
            request,
            &profile,
            &[],
            &mut Stats::default(),
            || Ok(()),
        )
        .unwrap();
        assert!(matches!(
            outcome,
            Outcome::Failed {
                code: "provider_authentication_failed"
            }
        ));
    }
}
