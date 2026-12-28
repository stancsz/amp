# Experiment045: live watch-to-Amp Up bridge

This experiment connects the flushed Rust `watch-window` event stream to one bounded Python worker. Orbit continues capturing the selected Chrome HWND while the worker locally validates and dispatches each triggered saved PNG through Amp Up’s reviewed `gpt-6.3-astra` route. One worker permits at most one provider process at a time; a capacity-two queue counts any dropped trigger. CDP changes AST-242 only after watcher frame2 is reported. Each dispatch has a unique non-overwriting RunId and one-shot marker. Returned plans are recorded; no desktop action is executed.

The exact request profile, transition sequence and expected trigger indices are in frozen-protocol.json (`frozen-protocol.json`).

## Result

Live attempt002 completed. The watcher sampled six frames from one owned HWND in 3,227 ms, triggered and saved frames1 and3, and continued sampling while the single-flight worker handled both requests. The queue dropped zero triggers. Frame1 waited4 ms for the worker; transition frame3 waited3,056 ms. The full bridge took about9.0 s from watcher start through the last result, with an estimated990 ms overlap versus serial capture-plus-provider wall time. This is one run, so the timing is descriptive.

Both Astra calls completed once and correctly reported AST-242 as In progress and Complete. They used3,232 input and62 output tokens, with0.7084 estimated Standard credits and a hypothetical$0.028336 API Standard list equivalent. Confirmed USD and subscription-unit charges are null. No actions were proposed or executed. The API equivalent is a reference estimate, not the user's subscription cost.

Attempt001 is preserved as a partial failure: the first request dispatched and completed, then bridge bookkeeping crashed before the second trigger was dispatched. Attempt002 uses fresh RunIds and is the successful run; no RunId was reused. Full evidence and receipts are under `runs/live-attempt-002/`; analysis.json (`analysis.json`) summarizes the audited result.

## Limits and next step

This validates a live capture-to-reviewed-inference bridge on one generated project-tracker UI sequence. It does not establish performance across independent apps, actual subscription cash cost, whole-PC energy, or Skydive/Freefall task parity. Next test fresh app workflows and longer bursts, reporting trigger age, queue depth, drops, task success, end-to-end completion time, direct/allowance charges, and whole-route power.
