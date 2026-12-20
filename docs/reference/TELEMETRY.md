# Receipts

Every structured consultation response embeds a [v1 receipt](../../schemas/receipt-v1.json). By default, run and decide append one local record to ~/.amp/telemetry.jsonl after flag parsing, including rejected requests and synthetic runs. Validation and utility commands do not log. Each record adds recorded_at_ms (Unix milliseconds at completion) and error_code (nullable) to the v1 fields. Filter synthetic runs and group by operation, version and model to compare failure rates, latency and usage. Completion alone cannot establish usefulness. Correlate independently verified results by receipt_id. No automatic upload or expiry occurs. Delete the file to clear history when idle.

Use --no-telemetry per consultation or set AMP_TELEMETRY=0 to disable automatic logging. Automatic write failures warn on stderr and set receipt_write_failed while preserving the consultation exit status. An explicit --receipt-file replaces automatic logging even with the environment setting and conflicts with --no-telemetry.

Use --receipt-file with a dedicated JSONL file to append a single record under an exclusive file lock. An invalid tail or I/O error yields exit 8 and receipt_write_failed. The original provider outcome remains visible. Never repeat a consultation to repair a log.

The effective profile records public settings including requested model and effort. Served model is fake after synthetic dispatch. On main, modality describes the text envelope. Optional attachments list media kinds and prepared dimensions, audio parameters or text byte counts. No attachment paths or contents are logged. Operation and profile may be null before validation completes. Dispatch count is zero or one. Opaque IDs and elapsed milliseconds vary. Unknown first-text time, input, output, reasoning, cached tokens, estimated USD, confirmed USD and subscription units remain null. Never add reasoning twice.

No prompt, response text, evidence, file paths, endpoints or credentials are recorded. Use public profile names. Synthetic execution provides no billing evidence. Future adoption and verification feedback belongs in separate local records.
