"""Click each repaired ZIP in the production browser and compare its content with the release."""
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
scratch=Path('.references/reader-archive-audit-v1')
(ROOT/scratch).mkdir(parents=True,exist_ok=True)
pages={'148-rule-drafts':'labs/rule-drafts','153-beat-preservation':'labs/beat-preservation',
       '157-warehouse-route':'labs/warehouse-route','158-two-counter':'labs/two-counter',
       '159-belief-query':'labs/belief-query','seed-delivery':'papers/seed-2x-evidence'}
releases=json.loads((HERE/'companion-releases.json').read_bytes())
jobs=[dict(page=pages[r['folder']],name=r['new'],slug=r['folder']) for r in releases]
for row in json.loads((HERE/'source-bundles.json').read_bytes()):
    path=Path(row['archive'])
    jobs.append(dict(page=pages[path.parent.name],name=path.name,slug=path.parent.name))
code="""async page => {
  const jobs=JOBS
  const done=[]
  for(const job of jobs){
    const home='http://127.0.0.1:4267/llm-from-zero/zh-cn/'+job.page
    if(page.url()!==home) await page.goto(home)
    const link=page.locator('.vp-doc a[href$="/'+job.name+'"]').first()
    const [file]=await Promise.all([page.waitForEvent('download'),link.click()])
    await file.saveAs('.references/reader-archive-audit-v1/'+job.name)
    if(await file.failure() || file.suggestedFilename()!==job.name) throw Error(job.name)
    done.push(job.name)
  }
  return done
}""".replace('JOBS',json.dumps(jobs))
proc=subprocess.run(['node',sys.argv[1],'-s=archives','run-code',code],cwd=ROOT,capture_output=True)
out=(proc.stdout+proc.stderr).decode('utf8',errors='replace').replace('\r\n','\n')
assert proc.returncode==0 and '### Result\n' in out,out[:800]
done,_=json.JSONDecoder().raw_decode(out.split('### Result\n')[1].lstrip())
assert done==[j['name'] for j in jobs]
for job in jobs:
    blob=(ROOT/scratch/job['name']).read_bytes()
    assert blob==(ROOT/'docs/public/labs'/job['slug']/job['name']).read_bytes()
    job['sha256']=sha256(blob).hexdigest()
(HERE/'browser-downloads.json').write_bytes((json.dumps(jobs,indent=2)+'\n').encode())
print(len(jobs))
