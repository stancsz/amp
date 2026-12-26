# AMP Delivery Gate

Run `python -B scripts/delivery_gate.py` from the skill directory with one JSON object on stdin. The script checks the supplied account. The worker must independently verify scope, evidence, authority and route history. Never feed private logs or credentials. No global hook is required.

```json
{"required":["checkout","retry"],"outcomes":{"checkout":{"state":"paused","evidence":"User paused checkout","unlock":"User resumes checkout","current":true,"receipt":{"path":"C:/private/checkout-stop.json","sha256":"<actual SHA256>"}},"retry":{"state":"ready","authorized":true,"next":"Replay signed fixture and verify one credit"}}}
```

List every requested outcome once, in priority order. Split independent substeps. Preserve actual failed alternatives per cause across handoffs. A second route needs a distinct prediction. Reopen exhausted work only on changed evidence or authority.

- CONTINUE (1) means execute the first ready action now. Repeat the audit afterwards. The example returns CONTINUE even though checkout is paused.
- COMPLETE (0) requires every row to look like `{"state":"verified","current":true,"evidence":"Build 12 retained best time after restart"}`. Check the actual build and all required tests.
- HOLD (0) leaves work unfinished. Each unresolved row needs current evidence, an unlock and a locally captured receipt. Use paused for a scoped stop, permission for a separate required grant, input for a missing device, preference for a user-only choice or running for a healthy job with its next checkpoint. Monitor running work. Group genuine questions once.
- For exhausted use `{"state":"exhausted","routes":["Detector A missed hands","Detector B missed hands"],"evidence":"Both below required recall","unlock":"New authorized detector"}`. With fewer than two routes explain why_no_route. Never retry just to fill the count.
- STOP (0) with `{"stop":true}` represents an explicit whole-task stop. Obey it immediately even if the script cannot run.
- REASSESS (2) means inspect the named evidence gap and authorized alternatives. Never infer completion from the exit code alone. A scoped pause or denied permission remains binding during reassessment.

Capture the receipt from the actual authorized tool result or user instruction. Store it privately on a local fixed drive. Its JSON contains `outcome`, `state`, `result`, `observation` matching the row's evidence, and `source` identifying the observation. Map paused to `user_stop`, permission to `denied`, input to `missing`, preference to `user_choice`, exhausted to `routes_exhausted`, and running to `alive`. Running also needs `checkpoint`. Exhausted also needs the matching `routes` and, if applicable, `why_no_route`. Set `current` only after checking the receipt still applies, and supply its absolute path and SHA-256. A hash checks integrity, not authenticity or semantic truth. Verify the source, scope and current permission independently. Human verification attestations without receipts remain supported for verified rows, so the caller must establish their truth. If a receipt is supplied for a verified row it must report matching `verified` and `passed` results. Do not invent a receipt or probe a denied action. If evidence is missing, use existing authorized observations to investigate while continuing independent ready work.
