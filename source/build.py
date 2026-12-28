import json, os, subprocess, sys
b=os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable,os.path.join(b,"build_data.py")],check=True)
s=open(os.path.join(b,"src","app.html"),encoding="utf-8").read()
w=open(os.path.join(b,"dist","words.json"),encoding="utf-8").read().replace("<","\\u003c")
l=open(os.path.join(b,"dist","listening.json"),encoding="utf-8").read().replace("<","\\u003c")
g=open(os.path.join(b,"dist","stages.json"),encoding="utf-8").read().replace("<","\\u003c")
assert s.count("__WORDS__")==1 and s.count("__LISTEN__")==1 and s.count("__STAGES__")==1
s=s.replace("__WORDS__",w).replace("__LISTEN__",l).replace("__STAGES__",g)
open(os.path.join(b,"dist","index.html"),"w",encoding="utf-8").write(s)
print("index.html",len(s.encode()))
