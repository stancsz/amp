from live import *

def clean(s):
    blocks=re.findall(r'^\x60{3}(?:py(?:thon)?)?\s*\n(.*?)^\x60{3}',s,re.M|re.S)
    return textwrap.dedent('\n'.join(blocks) if blocks else s).strip()+'\n'

def install(i,s):
    code=clean(s)
    funcs=ast.parse(code).body
    old=parts(i)
    if len(funcs)!=len(old) or any(not isinstance(x,ast.FunctionDef) or x.name!=y.name or x.decorator_list
                                   for x,y in zip(funcs,old)):
        raise ValueError('expected only '+tasks[i][3])
    data,path,*_=load(i)
    lines=data[path].splitlines(True)
    for x,y in reversed(list(zip(funcs,old))):
        block=''.join(code.splitlines(True)[x.lineno-1:x.end_lineno])
        lines[y.lineno-1:y.end_lineno]=[textwrap.indent(block,' '*y.col_offset)]
    return ''.join(lines)

def check(i,fixed=False,patch=None,probe=None):
    try:
        source=install(i,patch) if patch is not None else None
    except (SyntaxError,ValueError) as ex:
        return dict(status='invalid',detail=str(ex))
    if probe is not None:
        probe=clean(probe)
    data,path,test,k=load(i,fixed)
    key=digest(json.dumps([i,sorted(data.items()),source,probe,k,runner,IMAGE]))
    record=D/'runs'/(str(i+1)+'-'+key+'.json')
    if record.exists():
        return read(record)
    if '--execute' not in sys.argv or os.environ.get('CI'):
        raise ValueError(record)
    rc,output=run(i,fixed,source,probe)
    if rc in (125,126,127):
        raise ValueError(output[:300])
    passed=re.search(r'\b([1-9]\d*) passed',output)
    failed=re.search(r'\b([1-9]\d*) failed',output)
    status='green' if not rc and passed else 'red' if rc==1 and failed else 'invalid'
    detail=re.sub(r'0x[0-9a-f]{6,}','ADDR',output)
    detail=re.sub(r'in [0-9.]+s','',detail).strip()
    r=dict(status=status,rc=rc,passed=int(passed[1]) if passed else 0,failed=int(failed[1]) if failed else 0,
           detail=detail[:800]+'\n...\n'+detail[-500:] if len(detail)>1400 else detail,record=record.stem)
    record.parent.mkdir(exist_ok=True)
    save(record,r)
    return r

def evaluate(row):
    i=row['task_slot']-1
    seq=''.join(v[0] for v in row['owners'].values())
    shared,patch,test,goal=work(i,seq[:4])
    first=check(i,patch=patch)
    last=first
    if first['status']!='green':
        d,m,c,t,g,r=seq
        evidence=shared+[patch,first['detail']]
        advice=ask(i,'diagnosis'+d+m+c+g,g,'Diagnose this failed implementation from the observed report. Specify a changed method and preservation check in under 130 words. No patch.',evidence)
        patch=ask(i,'repair'+d+m+c+g,c,goal+' Repair the rejected implementation using the diagnosis.',evidence+[advice],2000)
        last=check(i,patch=patch)
    checks=[first,last,check(i,probe=test),check(i,True,probe=test),check(i,patch=patch,probe=test)]
    return dict(**row,seq=seq,status=[x['status'] for x in checks],refs=[x.get('record',x['detail']) for x in checks])

def controls(i):
    a,b=check(i),check(i,True)
    assert a['status']=='red' and b['status']=='green'
    rev=tasks[i][1]
    return dict(slot=i+1,parent=git(i,'rev-parse',rev+'^').decode().strip(),fix=git(i,'rev-parse',rev).decode().strip(),
                before=a['record'],after=b['record'])

def bytask(i):
    selected=[r for r in rows if r['task_slot']==i+1]
    for row in sorted(selected,key=lambda r:r['arm']!='directed'):
        if 'baseline' in sys.argv and row['arm']!='directed':
            continue
        result=evaluate(row)
        print(i+1,row['arm'],*result['status'],flush=True)

if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        if 'controls' in sys.argv:
            save(D/'controls.json',list(pool.map(controls,range(8))))
        else:
            list(pool.map(bytask,range(8)))
