use crate::{config::Profile, contract::*};

pub enum Transport {
    Answer(Vec<u8>),
    Insufficient,
    Abstained,
    Interrupted,
    Timeout,
    Failed,
}
pub trait Provider: Sized {
    fn check(&self, p: &Profile) -> Result<(), &'static str>;
    fn send(self, request: &Validated, p: &Profile) -> Transport;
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
    fn send(self, r: &Validated, p: &Profile) -> Transport {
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
                    text: "Synthetic insight".into(),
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
) -> Result<Outcome, &'static str> {
    provider.check(p)?;
    Ok(match provider.send(&r, p) {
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
        Transport::Timeout => Outcome::Uncertain {
            code: "timeout_after_dispatch",
        },
        Transport::Failed => Outcome::Failed {
            code: "provider_failure",
        },
    })
}
