from pathlib import Path
import subprocess,sys,json,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
group=sys.argv[1]
groups={
 'core':[('browser-start-v2','browser-start.js'),('browser-article-model','browser-article.js'),('browser-links','browser-links.js'),('browser-article-lab','browser-article.js'),('browser-interactions','browser-interactions.js'),('browser-responsive','browser-responsive.js')],
 'tools':[('browser-code','browser-code.js'),('browser-download','browser-download.js')],
 'reading':[('browser-reading','browser-reading.js'),('browser-search','browser-search-v2.js'),('browser-final','browser-final.js')],
}
records=[]
for label,name in groups[group]:
    start=time.time();result=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'pw.py'),label,'run-code','--filename',str(D/name)],cwd=R)
    records.append({'label':label,'exit_code':result.returncode,'seconds':time.time()-start})
    (D/('browser-group-'+group+'-v2.json')).write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if result.returncode:raise SystemExit(result.returncode)
