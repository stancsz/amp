from bench import *
import os, time, hashlib, re, threading, random, difflib
sys.path.insert(0,str(D.parent/'2026-12-20-workflow'))
from next import schedule, validate
rows=schedule()
validate(rows)
lock=threading.Lock()
models={'A':'gpt-6.3-astra','L':'gpt-6-luna'}
calls=D/'calls'
def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()
def read(path):
    return json.loads(path.read_text(encoding='utf8'))
def save(path,obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=True)+'\n',encoding='utf8')
def ask(i,key,owner,goal,facts,answer=450):
    name=f'{i+1}-{key}'
    path=calls/(name+'.json')
    model=models[owner]
    packet=dict(schema_version=1,operation='ask',goal=goal,evidence=facts,payload={})
    raw=json.dumps(packet)
    if path.exists():
        r=read(path)
        assert r['input']==digest(raw) and r['model']==model
        return r['text']
    if os.environ.get('CI') or os.environ.get('GITHUB_ACTIONS') or '--dispatch' not in sys.argv:
        raise ValueError(name)
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('OPENAI_','BABY_ASTRA_'))}
    args=['--request','-','--model',model,'--effort','medium','--context','8192',
          '--answer',str(answer),'--timeout-ms','90000']
    def invoke(*cmd):
        return sp.run(['amp',*cmd,*args],env=env,input=raw.encode(),capture_output=True)
    v=invoke('validate')
    if v.returncode or not json.loads(v.stdout)['valid']:
        raise ValueError(name,v.stdout[:400],v.stderr[:200])
    with lock:
        calls.mkdir(exist_ok=True)
        clock=calls/'start'
        if not clock.exists():
            with clock.open('x') as f:
                f.write(str(time.time()))
        if not 0<=time.time()-float(clock.read_text())<7090 or len(list(calls.glob('*.json')))>=280:
            raise ValueError('limit')
        path.touch(exist_ok=False)
        started=time.time()
    p=invoke('run','--provider','codex')
    result=json.loads(p.stdout)
    receipt=result['receipt']
    r=dict(input=digest(raw),started=started,status=result['status'],model=receipt['served_model'],
           id=receipt['receipt_id'],dispatches=receipt['dispatch_count'],synthetic=receipt['synthetic'],
           text=(result.get('contribution') or {}).get('text',''))
    save(path,r)
    print(name,r['status'],len(r['text']),flush=True)
    if p.returncode or r['model']!=model or r['synthetic'] or r['dispatches']!=1:
        raise ValueError(name)
    return r['text']

def material(i):
    data,path,*_=load(i)
    lines=data[path].splitlines(True)
    pkg,_,mod,target,_,_,brief=tasks[i]
    src='\n'.join(textwrap.dedent(''.join(lines[x.lineno-1:x.end_lineno])) for x in parts(i))
    return [f'Python 3.11. {pkg}.{mod} {target}. {brief}'+
            (' powers = [10**x for x in (3,6,9,12,15,18,21,24,27,30,33,100)]' if i==7 else ''),src]

def work(i,seq):
    d,m,c,t=seq
    facts=material(i)
    plan=ask(i,'plan'+d,d,'Decompose this bug fix into ordered obligations and identify the highest-risk assumption. Under 110 words. No code.',facts)
    method=ask(i,'method'+d+m,m,'Choose a concrete minimal algorithm and preservation constraints for the implementer. Under 140 words. No patch.',facts+[plan])
    shared=facts+[plan,method]
    codegoal='Return only Python source for the complete replacement def(s) shown, same names and signatures in order, no enclosing class, decorators, prose or fences. Preserve public behavior outside the fix. You may shorten docstrings. Use local imports if needed.'
    patch=ask(i,'code'+d+m+c,c,codegoal,shared,2000)
    test=ask(i,'test'+d+m+t,t,'Write one focused standalone pytest regression that fails before the fix and passes after. Include imports from the actual package. Return Python only, no fences or explanation. Use no external resources.',shared,800)
    return shared,patch,test,codegoal

if __name__=='__main__' and 'first' in sys.argv:
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda i:work(i,'AALA'),range(8)))
