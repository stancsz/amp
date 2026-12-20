"""Exploratory only. Apply every discriminating probe to every final green patch."""
from checks import *

def trial(i):
    valid={}
    green={}
    for row in rows:
        if row['task_slot']!=i+1:
            continue
        result=evaluate(row)
        first,last,parent,reference,_=result['status']
        d,m,c,t,g,_=result['seq']
        if last=='green':
            key='code'+d+m+c if first=='green' else 'repair'+d+m+c+g
            green[row['arm']]=key
        if parent=='red' and reference=='green':
            key='test'+d+m+t
            valid[key]=read(calls/f'{i+1}-{key}.json')['text']
    outcomes={}
    for key in sorted(set(green.values())):
        code=read(calls/f'{i+1}-{key}.json')['text']
        outcomes[key]={}
        for test,probe in valid.items():
            r=check(i,patch=code,probe=probe)
            outcomes[key][test]=[r['status'],r['record']]
    print(i+1,len(valid),len(outcomes),flush=True)
    return dict(slot=i+1,green=green,results=outcomes)

if __name__=='__main__':
    if '--dispatch' in sys.argv:
        raise SystemExit('no inference')
    with ThreadPoolExecutor(3) as pool:
        data=list(pool.map(trial,range(8)))
    path=D/'cross.json'
    if path.exists():
        assert read(path)==data
    else:
        save(path,data)
