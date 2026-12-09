"""Materialize the page from saved outputs and make a self-contained reader package."""
from base64 import b64encode
from pathlib import Path
import json
import sys

from part16_reader_archive import ROOT, pack

HERE = Path(__file__).resolve().parent
BASE = HERE/'part16-lab113'
LAB = ROOT/'labs/113-unified-multimodal'
PUBLIC = ROOT/'docs/public/labs/unified-results'
sys.path.insert(0, str(LAB))
import data_eval_v1 as d
import check_outputs as c


def rgb(img):
    return b64encode(bytes(d.flatten(img))).decode('ascii')


def make():
    scenes, _ = d.load_data(LAB/'results/data-v1')
    lock = c.read(BASE/'selection.json')
    summary = c.read(BASE/'test-audit.json')
    c.require(summary['checker_sha256'] == c.digest(LAB/'check_outputs.py'), 'checker changed')
    files = [ROOT/'LICENSE.md', ROOT/'THIRD_PARTY_NOTICES.md', BASE/'selection.json', BASE/'test-audit.json']
    files.extend(LAB/f for f in ['b_unified_experiment_v1.py','data_eval_v1.py','b-experiment-v1.json',
                                  'check_outputs.py','replay_pair.py','results/b-plan-v1/jobs.jsonl',
                                  'results/b-plan-v1/plan.json'])
    files.extend((LAB/'results/data-v1').glob('*.json*'))
    sids = ['f10-red-'+tone+'-top_left-solid' for tone in ['dim','bright']]
    index = dict(originals=[rgb(d.render(scenes[s])) for s in sids], runs={})
    for name, job in lock['jobs'].items():
        win = job['chosen']
        profile = job['profile']
        if profile['sharing'] == 'shared' and profile['seed'] == 11:
            model = BASE/'training'/name/('step-%06d.pt' % win['step'])
            c.require(c.digest(model) == win['checkpoint_sha256'], 'checkpoint')
            files.extend([model, model.with_suffix('.pt.sha256')])
        base = BASE/'test'/name
        files.append(base/'mixed/mixed.json')
        for mode in c.MODES:
            folder = base/mode
            stats = summary['jobs'][name][mode]
            c.require(stats['sample_sha256'] == c.digest(folder/'sample.json'), 'stale summary')
            files.extend(folder/s for s in ['sample.json','metrics.json','predictions.jsonl','raw.f32le'])
            preds = {p['request_id']:p for p in d.read_lines(folder/'predictions.jsonl')}
            results = {r['request_id']:r for r in c.read(folder/'metrics.json')['rows']}
            scores = {k[2:]:v['successes'] for k,v in stats['tasks'].items() if k.startswith('Q/')}
            answers = [preds[s+'/q-brightness']['answer'] for s in sids]
            data = []
            for rid in [sids[0]+'/r',sids[0]+'/e','test/g/red/top_left/solid/11']:
                img = preds[rid]['image']
                area = sum(max(p)-min(p) >= 40 for row in img for p in row)
                data.append(dict(request=rid, rgb=rgb(img), area=area, success=results[rid]['success']))
            key = '{sharing}|{representation}|{seed}|'.format(**profile)+mode
            index['runs'][key] = dict(step=win['step'], scores=scores, answers=answers, outputs=data)
    c.require(len(index['runs']) == 36, 'wrong view count')
    PUBLIC.mkdir(exist_ok=True, parents=True)
    target = PUBLIC/'index.json'
    target.write_bytes((json.dumps(index, separators=(',', ':'))+'\n').encode())
    files.append(target)
    pack('unified-results', PUBLIC/'unified-results.zip', files, GUIDE, HERE/'part16-lab113-bundle.json')


GUIDE = """第 1617 节 · 一对方块，四种任务

进入解压后含 labs、docs 和 research 的目录，运行
python -B -X utf8 labs/113-unified-multimodal/check_outputs.py

此步只需 Python 3.10 及以上标准库。按行读作作业名、验证选定步数、问答答对数、亮度答对数、重建完全相同数、合法生成数、编辑成功数。
这里打印的是完整推理条件。程序也检查移除源图和移除文字的两组结果，保留各自分母。
在 research/first-edition-review/part16-lab113/test 中，每个目录内的 raw.f32le 按 predictions.jsonl 给的字节偏移读取。单张有 768 个小端 float32 数。
包内有选点摘要、36 份完整测试输出和 12 个混合任务记录。原始训练、验证输出与混合任务的浮点文件留在完整仓库。

可选的第二步需要与记录匹配的 Python 3.13.7 和 PyTorch 2.9.1+cpu，使用两份本书原创小网络权重。只加载来源可信的文件。
python -B -X utf8 labs/113-unified-multimodal/replay_pair.py
它用共享主干、训练种子 11 的两份已选检查点各重算三种条件，每种含两问和三张图。若环境或输出不同，保留差异。
无需网络服务或云 GPU。未附带任何第三方预训练权重。许可和来源见根目录的 LICENSE.md 和 THIRD_PARTY_NOTICES.md。
"""


if __name__ == '__main__':
    make()
