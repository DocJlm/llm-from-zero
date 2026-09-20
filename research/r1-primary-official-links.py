"""Extract official version/resource links; fetch only bounded public metadata/text."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import urllib.request
from html.parser import HTMLParser

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/".references/r1-primary"

class Parser(HTMLParser):
 def __init__(self):super().__init__();self.links=[];self.current=None;self.parts=[];self.skip=0
 def handle_starttag(self,tag,attrs):
  if tag in ["script","style"]:self.skip+=1
  if tag=="a":self.current={"href":dict(attrs).get("href",""),"text":""}
 def handle_endtag(self,tag):
  if tag in ["script","style"]:self.skip=max(0,self.skip-1)
  if tag=="a" and self.current is not None:self.links.append(self.current);self.current=None
 def handle_data(self,data):
  if not self.skip and data.strip():self.parts.append(data.strip())
  if self.current is not None:self.current["text"]+=data.strip()+" "

def main():
 nature=Parser();nature.feed((BASE/"nature-article.html").read_text(encoding="utf-8"))
 links=[]
 for a in nature.links:
  if any(s in a["href"] for s in [".pdf","MOESM","supplementary","peer-review","reporting-summary"]):
   row={"text":a["text"].strip(),"href":a["href"]}
   if row not in links:links.append(row)
 github=(BASE/"github-repo.html").read_text(encoding="utf-8")
 commits=list(dict.fromkeys(re.findall(r'"currentOid":"([0-9a-f]{40})"',github)))
 if len(commits)!=1:raise ValueError(commits)
 sha=commits[0]
 records=[]
 for name in ["README.md","LICENSE"]:
  url=f"https://raw.githubusercontent.com/deepseek-ai/DeepSeek-R1/{sha}/{name}"
  req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
  with urllib.request.urlopen(req,timeout=30) as r:data=r.read()
  path=BASE/("github-"+name)
  with path.open("xb") as f:f.write(data)
  records.append({"path":path.relative_to(ROOT).as_posix(),"url":url,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"reading_state":"unread"})
 text="\n".join(nature.parts)
 path=BASE/"nature-article-text.txt";path.write_text(text,encoding="utf-8")
 packet={"created_utc":datetime.now(timezone.utc).isoformat(),"github_commit":sha,"nature_official_links":links,"records":records,"nature_text":{"path":path.relative_to(ROOT).as_posix(),"bytes":path.stat().st_size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"reading_state":"not_yet_read"}}
 out=ROOT/"research/manifests/r1-primary-official-links.json"
 with out.open("x",encoding="utf-8") as f:json.dump(packet,f,ensure_ascii=False,indent=2);f.write("\n")
 print(json.dumps(packet,ensure_ascii=False,indent=2))

if __name__=="__main__":main()
