"""between.py pack <file> | take <file>: a project packed on one system is taken in on the other. Said as it is."""
import json,os,pathlib,subprocess,sys,tempfile,hashlib
R=pathlib.Path(__file__).resolve().parents[1];do,at=sys.argv[1],pathlib.Path(sys.argv[2]).resolve()
T=pathlib.Path(tempfile.mkdtemp()).resolve();os.environ.update(HOME=str(T),USERPROFILE=str(T),FLOW3_HOME=str(T/'.flow3'));(T/'.flow3').mkdir()
sys.path[:0]=[str(R/'plugin/scripts'),str(R/'plugin/board')]
import re,moving,movein,tools
g=lambda d,*a:subprocess.run(['git','-c','user.name=x','-c','user.email=x@x','-c','core.autocrlf=false',*a],cwd=d,capture_output=True,text=True,encoding='utf-8').stdout.strip()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sid='11111111-2222-3333-4444-555555555555'
if do=='pack':
    d=T/'Documents'/'我的 小店';(d/'sub').mkdir(parents=True);(d/'页面.html').write_bytes('<h1>店</h1>\n'.encode());(d/'sub/a.txt').write_bytes(b'a\n');g(d,'init','-q');g(d,'add','-A');g(d,'commit','-qm','one');(d/'新的.txt').write_bytes('没存档\n'.encode())
    c=T/'.claude/projects'/re.sub(r'[^A-Za-z0-9]','-',str(d));c.mkdir(parents=True);(c/f'{sid}.jsonl').write_text(''.join(json.dumps({'type':'user','cwd':str(x),'sessionId':sid,'timestamp':'2026-12-01T00:00:00Z','message':{'role':'user','content':'hi'}},ensure_ascii=False,separators=(',',':'))+'\n' for x in (d,d/'sub')),encoding='utf-8')
    (T/'.flow3/projects.json').write_text(json.dumps([{'id':'shop','name':'我的 小店','path':str(d)}],ensure_ascii=False),encoding='utf-8')
    m,i=moving.pack(['shop'],False)
    with open(at,'wb') as f:moving.write(f,m,i)
    print('PACKED',sys.platform,at.stat().st_size,[ (p.get('id'),p.get('again'),p.get('left')) for p in m['projects']])
else:
    with open(at,'rb') as f:a,m,x=movein.lay(f)
    r=movein.place(a,m,x);p=r['projects'][0];d=pathlib.Path(p['path']).expanduser()
    print('TAKEN on',sys.platform,'missed',r['missed'],p['missed'],'at',d.relative_to(T).as_posix())
    print('ok ' if (d/'页面.html').read_bytes()=='<h1>店</h1>\n'.encode() and (d/'新的.txt').exists() else 'BAD','files');s=g(d,'status','--short').replace('"','');print('ok ' if g(d,'log','--format=%s')=='one' and s.count('\n')==0 and s.startswith('??') else 'BAD','git',repr(s))
    q=tools.ALL['claude'].mine(str(d));print('ok ' if [s['id'] for _,s in q]==[sid] else 'BAD','Claude chat found',q);print('cwd',json.loads(next((T/'.claude/projects').glob('*/*.jsonl')).read_text(encoding='utf-8').splitlines()[1])['cwd'].replace(str(T),'~'))
