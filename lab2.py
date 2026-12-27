import sys,time
from pathlib import Path
sys.path[:0]=[str(Path("plugin/scripts").resolve())]
import json,tools.typed as t,os
print("typed.CAN",t.CAN); s=time.time(); print("a program that is not there:",t.type_into(["nosuch.exe"],".",dict(os.environ),"x",b"zz",lambda:True,lambda:True,wait=2),round(time.time()-s,1))
s=time.time(); print("a program that ends at once:",t.type_into(["cmd.exe","/c","echo hi"],".",dict(os.environ),"x",b"zz",lambda:True,lambda:True,wait=6),round(time.time()-s,1))
