"""Export real, accepted Lab97 stage arrays for a read-only browser walkthrough."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/97-image-inputs'
RUN=LAB/'results/reference-v1'
TARGET=ROOT/'docs/.vitepress/theme/data/image-input-examples.json'


def identity(p):
    raw=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def main():
    if TARGET.exists():raise RuntimeError('preserve existing export; new version requires explicit update')
    report=json.loads((RUN/'report.json').read_bytes())
    assert report['status']=='passed' and report['case_count']==report['cases_passed']==44
    labels={'I01':'原始4×3图','O06':'应用EXIF方向6','G02':'方向6之后裁剪','G08':'等比例放入8×8','G09':'等比例放入7×7','G10':'最近邻：2×2缩成1×1','G11':'双线性：2×2缩成1×1','A01':'透明像素合成白底','A02':'透明像素合成黑底','A03':'明确丢弃透明度','C02':'相同编号：红蓝调色板','C03':'相同编号：绿黄调色板','T01':'灰度数值映到[-1,1]','T02':'明确使用BGR张量'}
    examples=[]
    for key,label in labels.items():
        path=RUN/'cases'/key/'trace.json';source=identity(path)
        expected=next(x for x in report['artifacts'] if x['path']==f'cases/{key}/trace.json')
        assert source['sha256']==expected['sha256']
        trace=json.loads(path.read_bytes());assert trace['status']=='completed'
        examples.append(dict(id=key,label=label,stages=trace['stages'],tensor=trace['tensor'],
                             rgb_size=trace['rgb_size'],valid_output_box=trace['valid_output_box'],
                             output_edge_to_input_edge=trace['output_edge_to_input_edge'],source=source))
    data=dict(origin='Lab97 reference-v1 actual CPU outputs; v2 expected-answer amendment',
              report=identity(RUN/'report.json'),scope='read-only display of saved stages, no browser image decoding, no model call',examples=examples)
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    with TARGET.open('xb') as f:f.write((json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n').encode('utf-8'))
    record=dict(status='exported_not_browser_verified',export=identity(TARGET),exporter=identity(Path(__file__)),report=data['report'],
                cases=list(labels),stages=sum(len(e['stages']) for e in examples),original_trace_arrays_unmodified=True)
    path=ROOT/'research/image-input-visual-export-v1.json'
    with path.open('xb') as f:f.write((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps(record,ensure_ascii=False))


if __name__=='__main__':main()
