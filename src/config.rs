pub type Result<T> = std::result::Result<T, &'static str>;
pub const MODEL: &str = "gpt-6.3-astra";

// Fixed consultation limits. There are no external profiles or tier overrides.
#[derive(serde::Serialize)]
pub struct Profile {
    pub model: String,
    pub effort: &'static str,
    pub answer: u32,
    pub edit_words: u32,
    pub prompt_tokens: u32,
    pub timeout_ms: u32,
}
impl Default for Profile {
    fn default() -> Self {
        Self {
            model: MODEL.into(),
            effort: "medium",
            answer: 2048,
            edit_words: 250,
            prompt_tokens: 2048,
            timeout_ms: 120_000,
        }
    }
}
