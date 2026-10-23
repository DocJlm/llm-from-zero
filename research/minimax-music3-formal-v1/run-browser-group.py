from pathlib import Path
import subprocess,sys,json,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
groups={'core':[('browser-start','browser-start.js'),('browser-article-model','browser-article.js'),('browser-links','browser-links.js'),('browser-article-lab','browser-article.js'),('browser-interactions','browser-interactions.js'),('browser-responsive','browser-responsive.js')], 'tools':[('browser-code','browser-code.js'),('browser-download','browser-download.js'),('browser-audio','browser-audio.js'),('browser-visual','browser-visual.js')], 'reading':[('browser-reading','browser-reading.js'),('browser-search','browser-search.js'),('browser-final','browser-final.js')]}
group=sys.argv[1];records=[];out=D/('browser-group-'+group+'.json');assert not out.exists()
for label,name in groups[group]:
    start=time.time();p=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'pw.py'),label,'run-code','--filename',str(D/name)],cwd=R);records.append({'label':label,'exit_code':p.returncode,'seconds':time.time()-start});out.write_text(json.dumps(records,indent=2)+'\n',encoding='utf8')
    if p.returncode:raise SystemExit(p.returncode)
