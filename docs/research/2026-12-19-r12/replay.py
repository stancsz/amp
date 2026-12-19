"""Offline only. Run python replay.py in any directory."""
import json, random, hashlib
from pathlib import Path
rows=json.loads(Path(__file__).with_name('records.json').read_text(encoding='utf8'))
assert [r['id'] for r in rows]==list(range(1,31))
for r in rows:
    i=r['id']
    calls=r['calls']
    for k in 'dlbhcjv':
        a=calls[k]
        expected=('gpt-6.3-astra','low') if k in 'hcj' else ('gpt-6-luna','medium')
        assert (a['model'],a['effort'])==expected and a['input']>0 and a['output']>0
    assert calls['c']['prompt_sha256']==calls['d']['prompt_sha256']==hashlib.sha256(r['task'].encode()).hexdigest()
    for judge,arms,seed,key in [('j','lbc',415,'primary'),('v','dlbc',811,'secondary')]:
        order=random.Random(i+seed).sample(arms,len(arms))
        vals=json.loads(calls[judge]['answer'].strip().removeprefix('```json').strip('`'))
        assert dict(zip(order,vals))==r[key] and len(vals)==len(arms)
        for arm in arms:
            scores=r[key][arm] if judge=='v' else r[key][arm]['scores']
            assert len(scores)==4 and all(type(x)==int and 0<=x<=m for x,m in zip(scores,[4,3,2,1]))
            r[judge+arm]=sum(scores)
    for k in calls:
        r[k]=calls[k]['input']+calls[k]['output']
for name,s in [('All',rows),('Engineering',rows[:6]),('Research',rows[6:11]),('Product',rows[11:16]),('UI',rows[16:21]),('Writing',rows[21:25]),('Operations',rows[25:])]:
    def total(k):return sum(r[k] for r in s)
    print(name,[total(k) for k in 'jl jb jc vd vl vb vc h c'.split()])
    if name=='All':
        assert [total(k) for k in 'jl jb jc vd vl vb vc h c'.split()]==[243,268,297,262,271,290,270,23521,22575]
        print('Token totals', {k:total(k) for k in 'dlbhcjv'})
        rng=random.Random(902)
        ratios=sorted(sum(r['jb'] for r in t)/sum(r['jc'] for r in t) for t in (rng.choices(rows,k=30) for _ in range(10000)))
        print('Paired task bootstrap',ratios[250],ratios[9749])
