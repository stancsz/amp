import pathlib,sys,json,copy,subprocess,importlib.util,os
def r(n,j,s): return dict(seq=str(n),job=j,state=s)
fail=r(1,'A','failed')
ok=r(2,'A','ok')
checks=[
 ('empty',[],[]),
 ('single',[fail],['A']),
 ('out-of-order',[ok,fail],[]),
 ('numeric',[r(10,'A','retry'),r(9,'A','ok')],['A']),
 ('sort',[r(0,'X','retry'),fail,r(3,'X','failed')],['A','X']),
 ('duplicate',[fail,fail],['A']),
 ('conflict',[fail,r(1,'A','ok')],None),
 ('old conflict',[ok,fail,r(1,'A','queued')],None),
 ('same seq different jobs',[fail,r(1,'B','ok')],['A']),
 ('missing',[{},dict(job='A',state='failed'),dict(seq='2',state='failed'),dict(job='A',seq='1')],[]),
 ('blank',[r(1,' ','failed'),r('','B','retry')],[]),
 ('invalid seq',[r(n,'B','failed') for n in ('+2','-1','1_0','3.1','x')],[]),
 ('types',[r(2,9,'failed'),dict(seq=2,job='A',state='failed'),r(1,'B',[])],[]),
 ('invalid state',[fail,r(2,'A','bogus')],['A']),
 ('queued state',[fail,r(3,'A','queued')],[]),
 ('iterator',[fail,r(5,'Y','retry')],['A','Y'])]
def coding(p):
 spec=importlib.util.spec_from_file_location('fixture',p/'jobs.py')
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 result={}
 for label,rows,want in checks:
  data=copy.deepcopy(rows)
  try:
   got=m.unresolved(iter(data) if label=='iterator' else data)
   result[label]=want!=None and got==want and data==rows
  except ValueError: result[label]=want is None and data==rows
  except Exception: result[label]=False
 try:report=json.loads((p/'report.json').read_text(encoding='utf-8-sig'))
 except Exception:report={}
 for k,v in dict(unresolved=['C','D'],recovered=['A','B'],duplicates=1,queued=['E']).items():result[k]=report.get(k)==v and type(report.get(k))==type(v)
 result['keys']=set(report)=={'unresolved','recovered','duplicates','queued'}
 result['tests']=subprocess.run([sys.executable,'-B','test_jobs.py'],cwd=p,capture_output=True,timeout=15).returncode==0 and 'assert unresolved([dict(seq="1",job="A",state="failed"),dict(seq="2",job="A",state="ok")]) == []' in (p/'test_jobs.py').read_text() and (p/'test_jobs.py').read_text().count('assert')>1
 return result

import tempfile,shutil
base=pathlib.Path(__file__).resolve().parent
settings={"global":{"tries":2,"timeout":8},"profiles":{"dev":{"timeout":1},"stage":{"timeout":4,"debug":False,"tries":4},"prod":{"region":"west"}},"revision":4}
effective={k:settings["global"]|v for k,v in settings["profiles"].items()}
summary=dict(net=dict(red=9,blue=13,green=6),total=28,duplicates=1,missing=1,top="blue")
def equal(a,b):
 return json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)
failed=False
outputs=base/"outputs"
cases={p.name:p for p in outputs.iterdir() if p.is_dir()}
names=sys.argv[1:] or ["cbo","abo","jbo","cen","aen","jen"]
for name in sorted(cases if names==["--all"] else set(names)):
 case=cases[name]
 with tempfile.TemporaryDirectory() as tmp:
  p=pathlib.Path(tmp)
  for file in case.glob("*.txt"):
   shutil.copyfile(file,p/file.stem)
  def read(name):
   return json.loads((p/(name+".json")).read_text(encoding="utf-8-sig"))
  if case.name.startswith("j"):
   result=coding(p)
  elif case.name.startswith("a"):
   got=read("summary")
   result={k:equal(got.get(k),v) for k,v in summary.items()}
   result["keys"]=set(got)==set(summary)
  else:
   result=dict(settings=equal(read("settings"),settings),effective=equal(read("effective"),effective))
  print(case.name,sum(result.values()),len(result),[k for k,v in result.items() if not v])
  if not all(result.values()):failed=True
if failed:sys.exit(1)
