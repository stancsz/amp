# Configuration

Proposed defaults are listed in [.env.example](../.env.example). The 800-token text ceiling excludes separately bounded media. Use low effort, one selection for decisions, 25 words for edits, 100 tokens for general feedback and 250 for new prompts. Answer targets are soft. Reasoning and total generation limits require provider support.

Resolve explicit flags, operation environment variables such as BABY_ASTRA_LOOK_EFFORT, global variables and then defaults, within enforced ceilings. Expose endpoint, protocol, media bounds, timeout, telemetry retention and budget settings. Start with a 30 s deadline, original-detail crops or 1280 px for fine text and 15 s for audio. Allow 8 s focused excerpts. Preview effective settings with secrets redacted.
