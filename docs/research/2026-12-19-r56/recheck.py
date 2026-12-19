import subprocess as sp,json,re,ast,concurrent.futures as cf
from pathlib import Path as P
def git(*args):return sp.check_output(['git','-C','upstream',*args]).decode()
def save(f,v):P(f).write_text(json.dumps(v,ensure_ascii=True,indent=1))
def read(f):return json.loads(P(f).read_text(encoding='utf8'))
def build(h):
 h=git('rev-parse',h).strip()
 files=['more_itertools/__init__.py','more_itertools/more.py','more_itertools/recipes.py','tests/__init__.py','tests/test_more.py','tests/test_recipes.py']
 src={f:git('show',h+':'+f) for f in files}
 parent={f:git('show',h+'^:'+f) for f in files[:3]}
 mod=next(f for f in files[1:3] if src[f]!=parent[f])
 tests=[]
 for f in files[4:]:
  diff=git('diff','-U0',h+'^',h,'--',f)
  starts=[int(i) for i in re.findall(r'^@@ .*?\+(\d+)',diff,re.M)]
  for c in ast.parse(src[f]).body:
   if isinstance(c,ast.ClassDef) and any(c.lineno<=x<=c.end_lineno for x in starts):tests.append(f[:-3].replace('/','.')+'.'+c.name)
 assert tests
 diff=git('diff','-U0',h+'^',h,'--',mod)
 nums=[int(i) for i in re.findall(r'^@@ -(\d+)',diff,re.M)]
 lines=parent[mod].splitlines()
 keep=sorted({j for n in nums for j in range(max(1,n-24),min(len(lines),n+19)+1)})
 return dict(hash=h,title=git('log','-1','--format=%s',h).strip(),mod=mod,tests=tests,src=src,parent=parent,keep=keep)
runner="""import json,sys,pathlib,subprocess
files,tests=json.load(sys.stdin)
for f,s in files.items():
 p=pathlib.Path(f);p.parent.mkdir(exist_ok=True);p.write_text(s)
sys.exit(subprocess.call(['python3','-B','-m','unittest',*tests]))
"""
def execute(files,tests):
 cmd=['docker','run','--rm','-i','--network','none','--read-only','--tmpfs','/tmp:rw,noexec,size=16m','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','192m','--cpus','1','--pids-limit','24','--user','65534','-w','/tmp','--entrypoint','timeout','sha256:0ae03e5822ba4c24aecb38933e6463ce5cd1d37ef705aec317785b18783ee1f3','12','python3','-c',runner]
 r=sp.run(cmd,input=json.dumps([files,tests]).encode(),stdout=sp.PIPE,stderr=sp.STDOUT,timeout=35)
 log=r.stdout.decode(errors='replace')
 return r.returncode==0 and bool(re.search(r'Ran [1-9]\d* tests?',log)),log[-1800:]
def validate(h):
 try:
  t=build(h);save(h+'.case',t)
  a,x=execute(t['src']|t['parent'],t['tests']);b,y=execute(t['src'],t['tests'])
  save(h+'.check',[a,x,b,y])
  print(h,a,b,len(t['keep']),t['tests'],(y if not b else x)[-110:],flush=True)
 except Exception as e:print(h,str(e)[:150],flush=True)

from playwright.sync_api import sync_playwright
root=P('todo/examples/javascript-es5')
jobs=[
('Complete only Invoice and show Active.',[['toggle','Invoice'],['filter','Active']]),
('Rename Call to Follow up, complete it and Invoice, then remove completed items. Show All.',[['edit','Call','Follow up'],['toggle','Follow up'],['toggle','Invoice'],['clear'],['filter','All']]),
('Complete everything, reopen Ship, then show Completed.',[['all'],['toggle','Ship'],['filter','Completed']]),
('Delete Invoice, add Archive, mark Archive done and show Active.',[['delete','Invoice'],['add','Archive'],['toggle','Archive'],['filter','Active']]),
('Complete Ship, then while viewing Completed rename Ship to Sent and return to All.',[['toggle','Ship'],['filter','Completed'],['edit','Ship','Sent'],['filter','All']]),
('Complete Call and Ship, then while viewing Active add Review, clear completed and remain on Active.',[['toggle','Call'],['toggle','Ship'],['filter','Active'],['add','Review'],['clear']])]
def browser(idx,actions):
 with sync_playwright() as p:
  b=p.chromium.launch(headless=True,executable_path=str(next((P.home()/'AppData/Local/ms-playwright/chromium_headless_shell-1255').rglob('chrome-headless-shell.exe'))));page=b.new_page();page.set_default_timeout(1600)
  def route(r):
   path=r.request.url.split('local.test/')[-1]
   if path=='':r.fulfill(path=str(root/'index.html'))
   elif path=='node_modules/todomvc-app-css/index.css':r.fulfill(path='todo.css',content_type='text/css')
   elif re.fullmatch('src/[a-z]+.js',path):r.fulfill(path=str(root/path))
   else:r.fulfill(status=204)
  page.route('**/*',route);page.goto('http://local.test/')
  def add(x):
   el=page.locator('.new-todo');el.fill(x);el.press('Enter')
  for name in ['Invoice','Call','Ship']:add(name)
  assert page.locator('.todo-list li').count()==3
  trace=[]
  for a in actions:
   op=a[0];trace.append(a)
   if op=='add':add(a[1])
   elif op=='clear':page.locator('.clear-completed').click()
   elif op=='all':page.locator('.toggle-all-label').click()
   elif op=='filter':page.get_by_role('link',name=a[1],exact=True).click();page.wait_for_timeout(65)
   else:
    label=page.get_by_text(a[1],exact=True).first
    row=label.locator('..').locator('..')
    if op=='toggle':row.locator('.toggle').click()
    elif op=='delete':label.hover();row.locator('.destroy').click()
    elif op=='edit':
     label.dblclick();ed=page.locator('.editing .edit');ed.fill(a[2]);ed.press('Enter')
    else:raise ValueError(op)
  def state():return page.locator('.todo-list li').evaluate_all("els=>els.map(e=>[e.querySelector('label').textContent,e.querySelector('.toggle').checked])")
  result=[page.locator('.filters .selected').inner_text(),state()]
  page.get_by_role('link',name='All',exact=True).click();page.wait_for_timeout(70);result.append(state());b.close()
  return result
def check(t,answer):
 try:
  v=json.loads(answer.strip().removeprefix('```json').strip('`'))
  if t['kind']=='product':return [v==t['ans'],'Check newest compatible non-yanked wheel and all rejected versions in descending PEP 440 order.']
  if t['kind']=='ui':
   assert isinstance(v,list) and len(v)<=15
   idx=t['idx'];state=browser(idx,v)
   trace=jobs[idx][1]
   ok=state==t['ans'] and (idx not in (1,4,5) or all(x in v for x in trace if x[0]=='edit') and (idx==1 or v.index(trace[1 if idx==4 else 2])<v.index(trace[2 if idx==4 else 3])))
   return [ok,str(state)]
  t0=case;mod=t0['mod'];files=t0['src']|t0['parent'];lines=files[mod].splitlines();limit=len(lines)+1
  for start,end,src in sorted(v['edits'],reverse=True):
   assert 1<=start<=end<limit and set(range(start,end+1))<=set(t0['keep']),'invalid or overlapping original line range'
   lines[start-1:end]=src.splitlines();limit=start
  files[mod]='\n'.join(lines)+'\n'
  ok,log=execute(files,t0['tests'])
  if ok and t['kind']=='multi':
   files['tests/test_regression.py']=v['test']
   good,x=execute(files,['tests.test_regression'])
   if not good:return [False,'New regression test failed on repair '+x]
   bad,y=execute(files|t0['parent'],['tests.test_regression'])
   if bad or 'FAILED (' not in y:return [False,'Regression test does not detect parent defect '+y]
   log+='\nNew test green '+x+'\nParent red '+y
  return [ok,log]
 except (ValueError,KeyError,TypeError,IndexError,AssertionError,AttributeError) as e:return [False,type(e).__name__+': '+str(e)[:300]]

if __name__=='__main__':
 import sys
 if sys.argv[1:]!=['--execute-in-docker']:raise SystemExit('Read README first. Explicit --execute-in-docker required.')
 rows=read(P(__file__).with_name('records.json'))
 from packaging.specifiers import SpecifierSet
 from packaging.version import Version
 assert sp.check_output(['git','-C','todo','rev-parse','HEAD']).decode().strip()=='ff43b02e59dfa604386bb382034b2cd07c2bcd8a'
 count=0
 for row in rows:
  t=row['task']
  if 'h' in t:
   case=build(t['url'].split('/')[-1])
   assert case['tests']==t['tests']
   assert not execute(case['src']|case['parent'],case['tests'])[0]
   assert execute(case['src'],case['tests'])[0]
  if t['kind']=='product':
   choices=sorted(t['choices'],key=lambda x:Version(x[0]),reverse=True)
   rejected=[v for v,s,y in choices if y or t['py'] not in SpecifierSet(s)]
   assert t['ans']==dict(ship=next(v for v,s,y in choices if v not in rejected),reject=rejected)
  for v in row['calls'].values():
   if 'result' not in v:continue
   assert check(t,v['answer'])[0]==v['result'][0],v['id']
   count+=1
 print('Rechecked outcomes',count)
