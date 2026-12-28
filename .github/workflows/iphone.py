import json,os,pathlib,queue,subprocess,sys,tempfile,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
R=pathlib.Path.cwd();S=R/'shots';S.mkdir(exist_ok=True);IDB=str(R.parent/'v/bin/idb')
def run(*a,t=120):
    try:r=subprocess.run(a,capture_output=True,text=True,timeout=t);return (r.stdout+r.stderr).strip()
    except Exception as e:return f'{type(e).__name__} {e}'
Q,A=queue.Queue(),queue.Queue()
class H(BaseHTTPRequestHandler):
    def out(s,b):
        s.send_response(200);s.send_header('Access-Control-Allow-Origin','*');s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
    def do_GET(s):
        try:c=Q.get(timeout=1)
        except queue.Empty:c=''
        s.out(c.encode())
    def do_POST(s):A.put(json.loads(s.rfile.read(int(s.headers['Content-Length']))));s.out(b'')
    def log_message(s,*a):pass
    def handle(s):
        try:super().handle()
        except OSError:pass
threading.Thread(target=ThreadingHTTPServer(('127.0.0.1',9050),H).serve_forever,daemon=True).start()
CH="<script>(async()=>{for(;;){try{const c=await(await fetch('http://127.0.0.1:9050/')).text();if(c){let r;try{r=await(new Function(c))()}catch(e){r='!! '+e}await fetch('http://127.0.0.1:9050/',{method:'POST',body:JSON.stringify(r===undefined?null:r)})}}catch(e){await new Promise(r=>setTimeout(r,400))}}})()</script>"
def js(c,t=30):
    while not A.empty():A.get()
    Q.put(c)
    try:return A.get(timeout=t)
    except queue.Empty:
        while not Q.empty():Q.get()
        return 'no answer'
MEAS="""const r=s=>{const e=document.querySelector(s);if(!e||getComputedStyle(e).visibility=='hidden')return null;const b=e.getBoundingClientRect();return [Math.round(b.top),Math.round(b.bottom)]};const v=visualViewport,a=document.querySelector('.app'),c=document.querySelector('.lveil');
const P=c?[...getComputedStyle(c).clipPath.matchAll(/(-?[\\d.]+)px (-?[\\d.]+)px/g)].map(m=>+m[2]).slice(-22,-1):[];
return {inner:innerHeight,vv:[Math.round(v.height),Math.round(v.offsetTop)],sY:Math.round(scrollY),kb:a.classList.contains('kb'),app:r('.app'),box:r('.composer .box'),tabs:r('.tabbar'),focus:document.activeElement.id,hole:P.length?[Math.round(Math.min(...P)),Math.round(Math.max(...P))]:null,tip:r('.ltip.on'),root:r('.lesson'),ring:r('.lring'),pT:Math.round(v.pageTop),html:r('html'),body:r('body'),tr:a.style.transform,ah:a.style.height}"""
REC="window.G=[];const m=new Function("+json.dumps(MEAS)+");let last='';const f=()=>{const x=m(),k=JSON.stringify(x);if(k!==last){last=k;G.push([Math.round(performance.now()),x])}requestAnimationFrame(f)};f();return 1"
devs=json.loads(run('xcrun','simctl','list','devices','available','-j'))['devices'];rt=next(k for k in sorted(devs,reverse=True) if 'iOS' in k and any('iPhone' in d['name'] and 'Pro' in d['name'] for d in devs[k])) if len(sys.argv)<2 else sys.argv[1]
D=next(d['udid'] for d in devs[rt] if 'iPhone' in d['name'] and 'Pro' in d['name']);print(rt,D)
print(run('xcrun','simctl','boot',D));print(run('xcrun','simctl','bootstatus',D,'-b',t=400)[-200:])
shot=lambda n:run('xcrun','simctl','io',D,'screenshot',str(S/(n+'.png')))
def tap(sel,name):
    x=js(f"const b=document.querySelector({json.dumps(sel)}).getBoundingClientRect();return [b.left+b.width/2,b.top+b.height/2,screen.width,screen.height,innerHeight,outerHeight]");print('  at',x)
    return x
def scene(name,off):
    for _ in range(40):
        if js("return !!document.querySelector('#say')") is True:break
        time.sleep(1)
    print('==',name);js(REC);film=subprocess.Popen(['xcrun','simctl','io',D,'recordVideo','--codec=h264','--force',str(S/(name+'.mp4'))],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(3);print('  before',js(MEAS));shot(name+'-0');x=tap('#say',name)
    js("document.querySelector('#say').focus();return 1")
    time.sleep(2.5);shot(name+'-3')
    time.sleep(1.5);print('  after ',js(MEAS))
    G=js('return G')
    js('document.activeElement.blur();return 1');time.sleep(2);print('  gone  ',js(MEAS));shot(name+'-9');film.send_signal(2);film.wait(60)
    for g in (G if isinstance(G,list) else [])[:45]:print('   ',g[0],json.dumps(g[1]))
B=[];U={}
def ready(what):
    end=time.time()+60
    while time.time()<end:
        if js(what,8) is True:return True
        time.sleep(.5)
    shot(f'never-{int(end)}');sys.exit('never ready '+what)
def presses(name,times):
    js("document.querySelector('#say').focus();return 1");time.sleep(3);js('document.activeElement.blur();return 1');time.sleep(2.5)  # one to warm up, not filmed
    film=subprocess.Popen(['xcrun','simctl','io',D,'recordVideo','--codec=h264','--force',str(S/(name+'.mp4'))],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(3)
    for i in range(times):
        print(name,i,js("document.querySelector('#say').focus();return 1"));time.sleep(2.5);x=js(MEAS);print('  up  ',x['box'],x['vv'],x['hole']) if isinstance(x,dict) else print(x)
        js('document.activeElement.blur();return 1');time.sleep(2.5);x=js(MEAS);print('  down',x['box'],x['vv'],x['hole']) if isinstance(x,dict) else print(x)
    film.send_signal(2);film.wait(60)
try:
    for n,(tag,plug) in enumerate((('old',R/'old/plugin'),('new',R/'plugin'))):
        T=pathlib.Path(tempfile.mkdtemp());F=T/'f';F.mkdir();P=T/'demo';(P/'flow').mkdir(parents=True);(P/'README.md').write_text('# demo\n');(P/'flow/decisions.md').write_text('# decisions\n')
        for c in (['init','-q'],['add','-A'],['-c','user.name=t','-c','user.email=t@localhost','commit','-qm','x']):subprocess.run(['git',*c],cwd=P,check=True)
        (F/'projects.json').write_text(json.dumps([{'id':'p','path':str(P),'name':tag,'ai':'claude'}]));(F/'settings.json').write_text('{"language":"中文"}');(F/'ready.json').write_text('["claude"]');(F/'feedback.json').write_text('{"on": false}')
        i=plug/'board/index.html';i.write_text(i.read_text().replace('</body>',CH+'</body>') if '</body>' in i.read_text() else i.read_text()+CH)
        port=9041+n;B.append(subprocess.Popen([sys.executable,'-B',str(plug/'board/server.py')],env={**os.environ,'FLOW3_HOME':str(F),'FLOW3_PORT':str(port),'FLOW_FEEDBACK':'http://127.0.0.1:9','FLOW_SOURCE':'http://127.0.0.1:9'}))
        for _ in range(90):
            if (F/'token').is_file():break
            time.sleep(1)
        U[tag]=(f'http://127.0.0.1:{port}',(F/'token').read_text().strip())
    time.sleep(3)
    for go in range(5):  # Safari does not always open the first address after a start
        run('xcrun','simctl','openurl',D,f'{U["old"][0]}/?token={U["old"][1]}');time.sleep(15)
        if js('return 1',25)==1:print('page answers, try',go+1,flush=True);break
        shot(f'no-page-{go}');print('page does not answer, try',go+1,flush=True);run('xcrun','simctl','terminate',D,'com.apple.mobilesafari');time.sleep(5)
    else:sys.exit('the page never answered')
    js(f"setTimeout(()=>location.href='{U['new'][0]}/?token={U['new'][1]}',50);return 1");time.sleep(8)
    for k in (1,2,3):
        for tag in ('old','new') if k%2 else ('new','old'):
            js(f"setTimeout(()=>location.href='{U[tag][0]}/p/p#chat',50);return 1");time.sleep(4);ready("return !!document.querySelector('#say')");time.sleep(3)
            presses(f'{tag}-plain-{k}',3)
            if k==1:
                js("const b=document.createElement('button');b.dataset.lesson='practice';document.body.append(b);b.click();return 1");time.sleep(8);ready("return !!document.querySelector('.ltip.on')&&!!document.querySelector('#say')");presses(f'{tag}-lesson-{k}',3)
finally:
    for b in B:b.terminate()
