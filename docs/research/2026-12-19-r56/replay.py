"""Offline evidence audit. Stored model text is never evaluated as code."""
from pathlib import Path
import json, hashlib, re
from collections import Counter
rows=json.loads(Path(__file__).with_name('records.json').read_text())
assert [r['id'] for r in rows]==list(range(1,41))
assert Counter(r['task']['kind'] for r in rows)==dict(fix=12,multi=8,debug=6,product=8,ui=6)
def digest(q):return hashlib.sha256(q.encode()).hexdigest()
counts=Counter()
for r in rows:
    i,t,c=r['id'],r['task'],r['calls']
    if i<=26:
        before,x,after,y=r['controls']
        assert not before and after and 'FAILED (' in x and 'OK' in y
    assert c['l']['prompt_hash']==c['a']['prompt_hash']==digest(t['q'])
    required={'l','a'}
    if not c['l']['result'][0]:
        required.update(['s','h','b']+[k+str(n) for k in 'xy' for n in (100,200,400,800)])
    if 's' in required and not c['s']['result'][0]:required.update('zuv')
    assert set(c)==required
    for k,v in c.items():
        astra=k[0] in 'ahxz'
        assert v['id']==str(i)+k and v['input']>0 and v['output']>0
        assert (v['served'],v['effort'])==( ('gpt-6.3-astra','low') if astra else ('gpt-6-luna','medium'))
        counts[k]+=v['input']+v['output']
        if 'packet' in v:
            assert digest(v['packet'])==v['prompt_hash']
            continue
        if k not in ('a','l'):
            prior='s' if k in ('u','v') else 'l'
            q=t['q']+'\nPrior rejected answer:\n'+c[prior]['answer']+'\nObserved failure:\n'+c[prior]['result'][1][-850:]+'\nRepair once. Return complete replacement JSON relative to original.'
            if k not in ('s','u'):q+='\nOptional independent hint: '+c['z' if k=='v' else 'h' if k=='b' else 'x'+k[1:]]['answer']
            assert digest(q)==v['prompt_hash']
        ok,log=v['result']
        if ok and i<=26:
            assert re.search(r'Ran [1-9]\d* tests?',log) and 'OK' in log
            if t['kind']=='multi':assert 'New test green' in log and 'Parent red' in log and 'FAILED (' in log
        if t['kind']=='product':
            try:match=json.loads(v['answer'].strip().removeprefix('```json').strip('`'))==t['ans']
            except ValueError:match=False
            assert match==ok
        if t['kind']=='ui':assert ok and log==str(t['ans'])
def passed(k):
    return {r['id'] for r in rows if r['calls'].get(k,r['calls'].get('s',r['calls']['l']) if k in ('u','v') else r['calls']['l'])['result'][0]}
a,l,s=map(passed,'als')
eligible=a-l
print('Calls',sum(len(r['calls']) for r in rows),'tokens',dict(counts))
print('Astra total',sum(x for k,x in counts.items() if k[0] in 'ahxz'),'eligible',sorted(eligible))
for k,h in [('a',None),('l',None),('s',None),('b','h'),('u',None),('v','z')]+[('y'+str(n),'x'+str(n)) for n in (100,200,400,800)]:
    p=passed(k)
    tokens=counts[h] if h else (counts['a'] if k=='a' else 0)
    print(k,len(p),round(100*len(p)/len(a),2),tokens,round(100*tokens/counts['a'],2),
          'rescued',sorted(p&eligible),'vs self +',sorted(p-s),'-',sorted(s-p),
          'all goals',bool(eligible) and len(p)*10>=9*len(a) and tokens*10<=counts['a'] and 2*len(p&eligible)>=len(eligible))
for kind in ('fix','multi','debug','product','ui'):
    group={r['id'] for r in rows if r['task']['kind']==kind}
    print(kind,[len(passed(k)&group) for k in ('l','s','b','a')])

# Post-hoc diagnostic only. Fix one missing array terminator after self-retry.
local=json.loads(Path(__file__).with_name('local.json').read_text())
assert set(local)=={'2s','10s','21l','24l'}
rescues=set()
for key,(ok,log) in local.items():
    i=int(key[:-1])
    original=rows[i-1]['calls'][key[-1]]['answer'].rstrip()
    assert original.endswith('"]}')
    assert json.loads(original[:-1]+']}')['edits']
    if ok:
        assert 'OK' in log
        if key.endswith('s'):rescues.add(i)
assert rescues=={2}
print('Retrospective self plus syntax correction', sorted(rescues), len(passed('u')|rescues))
assert passed('v')==passed('u')|rescues
