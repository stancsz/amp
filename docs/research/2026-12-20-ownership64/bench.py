import ast, io, json, subprocess as sp, tarfile, sys, textwrap
from pathlib import Path
from functools import cache
from concurrent.futures import ThreadPoolExecutor

D = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve()
IMAGE = 'sha256:0ae03e5822ba4c24aecb38933e6463ce5cd1d37ef705aec317785b18783ee1f3'
tasks = [
('toolz','d2eba03','itertoolz','interpose','toolz/tests/test_itertoolz.py','interpose','Empty inputs must give an empty iterable. Preserve lazy separator behavior.'),
('toolz','5a7e078','itertoolz','partition_all','toolz/tests/test_itertoolz.py','partition_all','Raise LookupError when a lying length would corrupt the padded final group. Preserve streaming and unsized inputs.'),
('boltons','eb65901','tableutils','Table._set_width to_text','tests/test_tableutils.py','','Render empty tables, None and numeric headers, short headers padded with None and absent headers with no header line. Preserve normal formatting and maxlen.'),
('boltons','73e22c9','statsutils','Stats._calc_pearson_type','tests/test_statsutils.py','pearson','Handle zero denominator in Pearson classification. For zero c0 use limiting type I for negative c2 and VI otherwise. Preserve other cases and precision.'),
('click','f67c2bb','utils','_make_default_short_help','tests/test_utils/test_make_default_short_help.py','','Avoid breaking short help at abbreviations followed by lowercase words. Preserve paragraph and marker rules and respect max_length including ellipsis.'),
('click','c53d373','core','Option.get_error_hint get_help_extra','tests/test_options.py','envvar','Fix show_envvar in help and missing option hints for sequences and empty values. Quote each name separately in hints. Support automatic prefix fallback in help.'),
('humanize','823ad60','filesize','naturalsize','tests/test_filesize.py','','Carry rounded values across unit boundaries e.g. 999999 to 1.0 MB. Respect custom formats, negative, GNU and binary modes and largest unit.'),
('humanize','ca892b3','number','intword','tests/test_number.py','intword','Fix large number rounding carry when float equality fails. Preserve nonuniform scale jumps, custom formatting and largest unit.')]
def git(i,*args):
    return sp.check_output(['git','-C',ROOT/tasks[i][0],*args])

@cache
def load(i,fixed=False):
    pkg,rev,module,target,test,k,brief = tasks[i]
    base = ('src/' if i>=4 else '')+pkg
    path = f'{base}/{module}.py'
    data = {}
    with tarfile.open(fileobj=io.BytesIO(git(i,'archive',rev if fixed else rev+'^',base))) as tar:
        for f in tar:
            if f.isfile() and f.name.endswith('.py'):
                data[f.name]=tar.extractfile(f).read().decode()
    data[test]=git(i,'show',rev+':'+test).decode()
    if pkg=='humanize':
        data['src/humanize/_version.py']="__version__ = '0.0.0'"
    if pkg=='click':
        data['tests/conftest.py']=git(i,'show',rev+':tests/conftest.py').decode()
    return data,path,test,k

@cache
def parts(i):
    data,path,*_=load(i)
    source=data[path]
    target=tasks[i][3]
    cls,_,names=target.rpartition('.')
    body=ast.parse(source).body
    if cls:
        body=next(x.body for x in body if isinstance(x,ast.ClassDef) and x.name==cls)
    return [next(x for x in body if isinstance(x,ast.FunctionDef) and x.name==n) for n in names.split()]

runner="""
import sys,json,pathlib
files,test,key=json.load(sys.stdin)
for name,text in files.items():
    path=pathlib.Path(name)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(text)
sys.path[:0]=['src','.']
import pytest
sys.exit(pytest.main(['-q','--disable-warnings','--tb=short','-p','no:cacheprovider',test,'-k',key]))
"""
def run(i,fixed=False,patch=None,probe=None):
    data,path,test,k=load(i,fixed)
    data=data.copy()
    if patch is not None:
        data[path]=patch
    if probe is not None:
        data.pop(test)
        test,k='test_probe.py',''
        data[test]=probe
    cmd=['docker','run','-i','--rm','--network','none','--read-only','--tmpfs','/tmp:rw,noexec,size=32m',
         '--cap-drop','ALL','--security-opt','no-new-privileges','--memory','256m','--cpus','1','--pids-limit','24',
         '--user','65534','-w','/tmp','-v',str(ROOT/'deps')+':/deps:ro','-e','PYTHONPATH=/deps',
         '--entrypoint','timeout',IMAGE,'15','python3','-B','-c',runner]
    p=sp.run(cmd,input=json.dumps([data,test,k]).encode(),stdout=sp.PIPE,stderr=sp.STDOUT,timeout=75)
    return p.returncode,p.stdout.decode(errors='replace').strip()

if __name__=='__main__':
    def control(n):
        i=n//2
        code,out=run(i,bool(n%2))
        print(n,i+1,code,[x.name for x in parts(i)],out[-450:],flush=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(control,range(16)))
