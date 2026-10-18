"""Download selected official metric source text at observed fixed commits; no weights."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request,urlopen
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-video-generation/evaluation-v1'
REPOS={
 'fvd-code':('google-research/google-research','3ef52111c1fabc301880818f5a547570e926a76b',[
  'LICENSE','frechet_video_distance/README.md','frechet_video_distance/frechet_video_distance.py','frechet_video_distance/example.py']),
 'vbench-code':('Vchitect/VBench','fd18b3d055cb0fc6f066ca90fe2c3c8cbb698490',[
  'LICENSE','README.md','README-FAQ.md','evaluate.py','static_filter.py','scripts/cal_final_score.py','scripts/constant.py',
  'vbench/__init__.py','vbench/utils.py','vbench/subject_consistency.py','vbench/background_consistency.py',
  'vbench/temporal_flickering.py','vbench/motion_smoothness.py','vbench/dynamic_degree.py','vbench/color.py',
  'vbench/imaging_quality.py','vbench/aesthetic_quality.py'])}


def main():
    output=ROOT/'research/manifests/multimodal-video-evaluation-code-v1.json';assert not output.exists()
    report=dict(created_at=datetime.now(timezone.utc).isoformat(),repositories={},files=[],failures=[],
                reading_state='not_read',weights_or_videos_downloaded=False,commit_lookup_tool='4e6aff')
    tasks=[]
    for key,(repo,commit,files) in REPOS.items():
        report['repositories'][key]=dict(repository=repo,commit=commit)
        for name in files:tasks.append((key,repo,commit,name))
    def one(item):
        key,repo,commit,name=item;url=f'https://raw.githubusercontent.com/{repo}/{commit}/{name}'
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-primary-reader'}),timeout=40) as response:data=response.read(2_000_001)
        assert len(data)<=2_000_000
        text=data.decode('utf8');p=BASE/key/'source'/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(data)
        return dict(repository=key,source_path=name,path=p.relative_to(ROOT).as_posix(),url=url,
                    bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),lines=len(text.splitlines()))
    with ThreadPoolExecutor(max_workers=4) as pool:
        for item,future in zip(tasks,[pool.submit(one,t) for t in tasks]):
            try:report['files'].append(future.result())
            except Exception as exc:report['failures'].append(dict(source=item,error=repr(exc)))
    with output.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(files=[dict(repo=r['repository'],path=r['source_path'],lines=r['lines']) for r in report['files']],failures=report['failures']),ensure_ascii=False))
    if report['failures']:raise SystemExit(1)


if __name__=='__main__':main()
