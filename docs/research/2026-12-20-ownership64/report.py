"""Offline scoring of the recorded matrix. No candidate code, network or CLI."""
from collections import Counter
import hashlib, json, sys
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'2026-12-20-workflow'))
from next import schedule,validate,ARMS

def read(path):
    return json.loads(path.read_text(encoding='utf8'))

def get(ref):
    r=read(D/'runs'/(ref+'.json'))
    if r['status']=='green':
        assert r['rc']==0 and r['passed']>0 and r['failed']==0
    elif r['status']=='red':
        assert r['rc']==1 and r['failed']>0
    else:
        assert r['status']=='invalid'
    return r['status']

def scores(results):
    validate(results)
    assert len(results)==64
    indexed={}
    for row,plan in zip(results,schedule()):
        assert all(row[k]==v for k,v in plan.items())
        slot=row['task_slot']
        first,last,parent,reference,candidate=row['status']
        assert len(row['refs'])==5
        for ref,state in zip(row['refs'],row['status']):
            if ref.startswith(str(slot)+'-'):
                assert get(ref)==state
            else:
                assert state=='invalid' and ref
        if first=='green':
            assert row['refs'][0]==row['refs'][1]
        indexed[slot,row['arm']]=dict(first=first=='green',final=last=='green',
            test=parent=='red' and reference=='green',
            joint=parent=='red' and reference==candidate==last=='green',
            accepted_tests_disagree=parent=='red' and reference=='green' and last=='green' and candidate!='green')
    for slot in range(1,9):
        block={r['arm']:r for r in results if r['task_slot']==slot}
        ref=block['directed']['refs']
        assert block['without_release']['refs']==ref
        assert block['without_test_design']['refs'][:2]==ref[:2]
        assert block['without_diagnosis']['refs'][0]==ref[0]
        assert all(block[a]['refs'][2:4]==ref[2:4] for a in ['direct','without_diagnosis'])
        for a,r in block.items():
            pick=r['release']
            reviewer='solo' if r['owners']['release']=='Luna' else 'directed'
            assert pick==block[reviewer]['release']
            viable=[x for x in ('direct','directed') if indexed[slot,x]['first']]
            indexed[slot,a]['release']=pick in viable or (not viable and pick=='HOLD')
    output={}
    for arm in ARMS:
        metrics={}
        for metric in indexed[1,arm]:
            ok={i for i in range(1,9) if indexed[i,arm][metric]}
            base={i for i in range(1,9) if indexed[i,'directed'][metric]}
            metrics[metric]=dict(n=len(ok),of=8,slots=sorted(ok),lost=sorted(base-ok),
                                 gained=sorted(ok-base),net=len(ok)-len(base))
        output[arm]=metrics
    return output

def receipts():
    ids=set()
    totals=Counter()
    start=float((D/'calls/start').read_text())
    for p in (D/'calls').glob('*.json'):
        r=read(p)
        assert r['dispatches']==1 and not r['synthetic'] and r['id'] not in ids
        assert r['status']=='completed' and r['text'].strip()
        assert 0<=r['started']-start<7200
        ids.add(r['id'])
        totals[r['model']]+=1
    assert len(ids)<=280
    return dict(totals)

def audit():
    data=read(D/'cross.json')
    failures=[]
    total=0
    for block in data:
        for key,tests in block['results'].items():
            for test,(state,ref) in tests.items():
                total+=1
                assert get(ref)==state
                if state!='green':
                    failures.append((block['slot'],key))
    assert total==63 and Counter(failures)=={(1,'codeLAL'):4,(1,'codeLLL'):4}
    width=read(D/'sensitivity.json')
    assert len(width)==7
    for key,(state,ref) in width.items():
        assert get(ref)==state
        assert (state=='green')==(key in ('repairAALA','repairAALL'))
    print('Cross-checks 55/63 green. Literal width 2 passed by two of six repairs.')

if __name__=='__main__':
    manifest=D/'SHA256SUMS'
    if manifest.exists():
        for line in manifest.read_text().splitlines():
            h,name=line.split('  ',1)
            assert hashlib.sha256((D/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h,name
    controls=read(D/'controls.json')
    assert len(controls)==8
    for c in controls:
        assert get(c['before'])=='red' and get(c['after'])=='green'
    summary=scores(read(D/'matrix.json'))
    assert summary==read(D/'metrics.json')
    audit()
    totals=receipts()
    assert totals=={'gpt-6.3-astra':75,'gpt-6-luna':94}
    print(totals)
    print('arm   first final test joint release (of 8)')
    for a,m in summary.items():
        print(a,*(m[k]['n'] for k in ('first','final','test','joint','release')))
