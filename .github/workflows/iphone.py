import json,os,pathlib,subprocess,sys,tempfile,time,urllib.request,urllib.error,base64
R=pathlib.Path.cwd();S=R/'shots';S.mkdir(exist_ok=True);T=pathlib.Path(tempfile.mkdtemp());F=T/'f';F.mkdir();P=T/'demo';(P/'flow').mkdir(parents=True);(P/'README.md').write_text('# demo\n');(P/'flow/decisions.md').write_text('# decisions\n')
for c in (['init','-q'],['add','-A'],['-c','user.name=t','-c','user.email=t@localhost','commit','-qm','x']):subprocess.run(['git',*c],cwd=P,check=True)
(F/'projects.json').write_text(json.dumps([{'id':'p','path':str(P),'name':'demo','ai':'claude'}]));(F/'settings.json').write_text('{"language":"中文"}');(F/'ready.json').write_text('["claude"]');(F/'feedback.json').write_text('{"on": false}')
board=subprocess.Popen([sys.executable,'-B',str(R/'plugin/board/server.py')],env={**os.environ,'FLOW3_HOME':str(F),'FLOW3_PORT':'9041','FLOW_FEEDBACK':'http://127.0.0.1:9','FLOW_SOURCE':'http://127.0.0.1:9'})
drv=subprocess.Popen(['safaridriver','-p','4444']);U='http://127.0.0.1:9041'
def rq(m,p,b=None,t=240):
    q=urllib.request.Request('http://127.0.0.1:4444'+p,method=m,data=None if b is None else json.dumps(b).encode(),headers={'Content-Type':'application/json'})
    try:return json.load(urllib.request.urlopen(q,timeout=t))['value']
    except urllib.error.HTTPError as e:raise RuntimeError(e.read().decode()[:600])
time.sleep(5);sid=None
MEAS="""const r=s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();return [Math.round(b.top),Math.round(b.bottom)]};const v=visualViewport,a=document.querySelector('.app'),c=document.querySelector('.lveil');
const P=c?[...getComputedStyle(c).clipPath.matchAll(/(-?[\\d.]+)px (-?[\\d.]+)px/g)].map(m=>+m[2]).slice(-22,-1):[];
return {inner:innerHeight,vv:[Math.round(v.height),Math.round(v.offsetTop),Math.round(v.pageTop)],scrollY:Math.round(scrollY),kb:a.classList.contains('kb'),app:r('.app'),box:r('.composer .box'),tabs:r('.tabbar'),focus:document.activeElement.id,hole:P.length?[Math.round(Math.min(...P)),Math.round(Math.max(...P))]:null,tip:r('.ltip.on'),safe:getComputedStyle(document.documentElement).getPropertyValue('--safe-b')}"""
REC="window.G=[];const m=new Function(arguments[0]);let last='';const f=()=>{const x=m(),k=JSON.stringify(x);if(k!==last){last=k;G.push([Math.round(performance.now()),x])}requestAnimationFrame(f)};f()"
def js(s,*a):return rq('POST',f'/session/{sid}/execute/sync',{'script':s,'args':list(a)})
def go(u):rq('POST',f'/session/{sid}/url',{'url':u})
def shot(n):subprocess.run(['xcrun','simctl','io','booted','screenshot',str(S/(n+'.png'))],capture_output=True)
def tap(sel):
    x=js("const b=document.querySelector(arguments[0]).getBoundingClientRect();return [Math.round(b.left+b.width/2),Math.round(b.top+b.height/2)]",sel);print('  tap',sel,x)
    rq('POST',f'/session/{sid}/actions',{'actions':[{'type':'pointer','id':'f','parameters':{'pointerType':'touch'},'actions':[{'type':'pointerMove','duration':0,'x':x[0],'y':x[1]},{'type':'pointerDown','button':0},{'type':'pause','duration':80},{'type':'pointerUp','button':0}]}]})
def scene(name,then):
    try:
        print('==',name,flush=True);js(REC,MEAS);print('  before',js(MEAS));shot(name+'-0');then()
        for i in (1,2,3):time.sleep(.5);shot(f'{name}-{i}')
        time.sleep(1);print('  after ',js(MEAS))
        for t,x in js('return G')[:60]:print('   ',t,json.dumps(x))
    except Exception as e:print('  !!',type(e).__name__,e,flush=True)
def practice():
    go(U+'/p/p#chat');time.sleep(3);js("const b=document.createElement('button');b.dataset.lesson='practice';document.body.append(b);b.click()");time.sleep(9)
try:
    for i in range(3):
        try:sid=rq('POST','/session',{'capabilities':{'alwaysMatch':{'browserName':'safari','platformName':'iOS','safari:useSimulator':True,'safari:deviceType':'iPhone'}}})['sessionId'];break
        except Exception as e:print('session',e,flush=True);time.sleep(15)
    print(subprocess.run(['xcrun','simctl','list','devices','booted'],capture_output=True,text=True).stdout)
    go(f'{U}/?token={(F/"token").read_text().strip()}');time.sleep(3)
    go(U+'/p/p#chat');time.sleep(3);print(js('return navigator.userAgent'))
    scene('plain',lambda:tap('#say'))
    practice();scene('lesson',lambda:tap('#say'))
    practice();js("document.querySelector('.ltip [data-lx]').click()");time.sleep(4);scene('quit',lambda:tap('#say') if js("return !!document.querySelector('#say')") else None)
finally:
    if sid:
        try:rq('DELETE',f'/session/{sid}')
        except Exception as e:print(e)
    drv.terminate();board.terminate()
