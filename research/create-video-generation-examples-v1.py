"""Bind browser teaching anchors to already saved evidence; no experiments rerun."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]


def main():
    paths=['labs/112-video-generation/a-inputs-v1.json','labs/112-video-generation/a-expected-v1.json',
           'labs/112-video-generation/results/c4-sampler-recheck-v1/report.json',
           'labs/112-video-generation/c_release_interfaces_v1.py',
           'labs/112-video-generation/results/e-evaluation-report-recheck-v1/report.json',
           'labs/112-video-generation/results/b-design-first-v1/report.json']
    sources=[]
    for name in paths:
        data=(ROOT/name).read_bytes();sources.append(dict(path=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    data=dict(schema='lab112-video-teaching-anchors-v1',scope='finite existing evidence and independent formulas; not model outputs',
        sources=sources,A_expected=json.loads((ROOT/paths[1]).read_bytes()),
        additional_anchors=dict(Cog13=dict(visual_tokens=17550,joint_tokens=17776,correct_frames=49,wrong_reset_frames=34,latent_bf16_bytes=2246400),
             subject=dict(pairs=3/8,videos=7/12),color=dict(conditional=.5,coverage=.25,all_frames=.125),
             hypothetical_requests=dict(planned=96,returned=80,success=60,planned_success=.625,returned_success=.75)))
    path=ROOT/'docs/.vitepress/theme/data/video-generation-examples.json'
    with path.open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(path=str(path),bytes=path.stat().st_size,sources=len(sources)),ensure_ascii=False))


if __name__=='__main__':main()
