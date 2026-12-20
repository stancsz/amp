"""One final review of aggregate evidence, outside the 64 assignments."""
from live import *
from report import scores

summary=scores(read(D/'matrix.json'))
evidence=[
    'Goal: find where to put amp in Luna engineering. Eight public historical Python tasks from Toolz, Boltons, Click and Humanize x eight assignments. All 8 parents failed selected regression checks and 8 fixes passed. 168 independent stage requests with reused prefixes, directed first. Models saw source excerpts and submitted functions and tests. Isolated host executed. One repair on upstream failure. No generated test influenced patch.',
    'Slots passing per arm. Test means model pytest red on parent and green on upstream fix. Joint also requires final candidate green on both. Release is a separate blind source-only pick from direct, directed and parent or hold.',
    json.dumps({a:{k:m[k]['slots'] for k in ['first','final','test','joint','release']} for a,m in summary.items()}),
    'Slot 1 all four discriminating tests reject the changed consumption timing in solo and Luna-decomposition code. Slot 5 upstream requires three dots even at width 2 despite brief. Directed obeys width 2 but fails upstream. Slot 6 both diagnoses identify scope issue but Luna repair after Luna guidance produces invalid Python. Release both reviewers fail slots 5 and 6. Proposed next experiment: Astra preservation constraints and targeted recovery, Luna focused test, verify reference and run gates before release.',
]
if __name__=='__main__':
    print(ask(8,'reviewA','A','Judge whether the requested 64-assignment decision ownership comparison supports this workflow. Identify concrete reporting corrections, threats and the most useful next experiment. Under 230 words.',evidence,650))
