"""Rebind the recorded packets and outcomes to pinned source, without dispatch."""
from release import *
from report import scores,receipts

if __name__=='__main__':
    if '--dispatch' in sys.argv:
        raise SystemExit('no inference during replay')
    assert [controls(i) for i in range(8)]==read(D/'controls.json')
    results=[dict(**evaluate(row),release=release(row['task_slot']-1,row['owners']['release'][0])) for row in rows]
    summary=scores(results)
    print(receipts())
    for name,obj in [('matrix',results),('metrics',summary)]:
        path=D/(name+'.json')
        if path.exists():
            assert read(path)==obj
        else:
            save(path,obj)
