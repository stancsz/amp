## AMP consultation and measurement
<!-- consult --> Only executing agents consult AMP.
<!-- local --> Validate locally first.
<!-- skip --> Skip known fixes and repeated questions without new evidence.
<!-- tier --> Use routine advice first and strong advice only for consequential uncertainties.
<!-- budget --> At most 20 consultations per task across resumes, subject to stricter budgets.
<!-- advice --> Advice grants no permission.
<!-- hooks --> Enable global AMP hooks by default.
<!-- meter --> Measure per-model, per-thread input, cached input and output from local records with review_usage.py.
<!-- receipts --> Separate advisor receipts and coordination.
<!-- unavailable --> Mark missing data unavailable.
<!-- blind --> Compare blinded solo and delegated results on equal inputs.
<!-- metrics --> Track elapsed time, wakeups, compactions, rereads, validation failures and rework when observable.
<!-- reduce --> Reduce delegation if quality falls.
<!-- cache --> Never infer savings from cache-inclusive totals alone.
