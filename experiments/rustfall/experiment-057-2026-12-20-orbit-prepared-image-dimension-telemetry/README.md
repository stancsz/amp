# Experiment057: prepared-image dimension telemetry

## Evidence and decision

Experiment056's fresh Astra receipt reports its prepared image attachment at 1280×902, while the saved PNG attached by Rust is 1460×1029. The receipt confirms the Amp preparation step reduced the image before provider dispatch. E054's original dimensions remain useful for reproducing the source frame, but they do not record the prepared receipt dimensions needed to explain image-token usage.

Keep both measurements in future Amp events: `input_image_width_px` and `input_image_height_px` for the exact saved frame, plus `amp_prepared_image_width_px` and `amp_prepared_image_height_px` from the Amp receipt attachment. If the receipt does not report exactly one well-formed image attachment, the prepared dimensions remain null; the result is preserved and is not rejected because telemetry is incomplete.

## Verification and limits

The event schema is now version 3. Offline tests cover source/prepared dimension serialization and receipt parsing for one, zero, multiple, and malformed image attachments. E056 supplies one real receipt showing 1460×1029 → 1280×902; this instrumentation change does not resize images, change provider behavior, or establish a cost reduction. No additional inference or desktop capture ran for E057.
