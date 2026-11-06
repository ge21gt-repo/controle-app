"""Monta dist/index.html (arquivo único) a partir de src/ + data/."""
import json,os
s=lambda p:open(p,encoding="utf-8").read()
h=s("src/index.template.html").replace("/*CSS*/",s("src/style.css"))
dump=lambda p:json.dumps(json.load(open(p,encoding="utf-8")),ensure_ascii=False).replace("</","<\\/")
h=h.replace("/*DATA*/","window.DATA="+dump("data/issues.json")+";window.COMMITS="+dump("data/commits.json")+";")
h=h.replace("/*JS*/",s("src/app.core.js")+"\n"+s("src/app.home.js")+"\n"+s("src/app.drawer.js"))
os.makedirs("dist",exist_ok=True); open("dist/index.html","w",encoding="utf-8").write(h)
assert "ATATT" not in h, "token detectado no build!"
print("dist/index.html",len(h),"bytes")
