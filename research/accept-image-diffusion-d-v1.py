"""Receive D design and saved finite arithmetic; do not execute any model job."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import hashlib
import json
import math
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return json.loads((ROOT / p).read_text(encoding='utf-8'))


def ident(p):
    b = (ROOT / p).read_bytes()
    return {'path': p, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def verify(r):
    assert ident(r['path']) == {k: r[k] for k in ('path', 'bytes', 'sha256')}, r['path']


def append(p, text):
    f = ROOT / p
    f.write_bytes(f.read_bytes() + ('\n\n' + text.strip() + '\n').encode('utf-8'))


out = ROOT / 'research/image-diffusion-d-acceptance-v1.json'
assert not out.exists()
parent = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
assert parent == 'b2f0f9c697ca57f3c3b34f1bb7456461be9349d4'
manifest_path = 'research/manifests/multimodal-image-diffusion-d-resources-v1.json'
acq = read(manifest_path)
assert acq['completed'] and len(acq['files']) == 13
assert sum(r['bytes'] for r in acq['files']) == 2134713
assert acq['torch_commit'] == 'd38164a545b4a4e4e0cf73ce67173f70574890b6'
blobs = 0
for r in acq['files']:
    verify(r)
    if 'git_blob_sha1' in r:
        b = (ROOT / r['path']).read_bytes()
        assert hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest() == r['git_blob_sha1']
        blobs += 1
assert blobs == acq['git_blobs_verified'] == 2
ledger_path = 'research/reading/multimodal-image-diffusion-d-resources-v1-ledger.json'
ledger = read(ledger_path)
assert len(ledger['code_entries']) == ledger['code_files_partial'] == 3
assert ledger['code_files_full'] == 0
assert sum(r['lines_read'] for r in ledger['code_entries']) == ledger['code_lines_read'] == 686
for r in ledger['code_entries']:
    verify(r['source'])
    assert r['status'] == 'partial' and r['observations'] and r['tools']
    lines = (ROOT / r['source']['path']).read_text(encoding='utf-8').splitlines()
    assert len(lines) == r['total_lines']
    seen = set()
    for a, z in r['ranges_inclusive']:
        assert 1 <= a <= z <= len(lines)
        selected = set(range(a, z + 1))
        assert not seen.intersection(selected)
        seen.update(selected)
    assert len(seen) == r['lines_read']
assert len(ledger['documentation_entries']) == ledger['documentation_pages'] == 9
for r in ledger['documentation_entries']:
    verify(r['source'])
    assert r['scope'] and r['observations'] and r['tools']
assert ledger['new_paper_or_Datawhale_full_readings'] == 0

freeze_path = 'research/image-diffusion-d-design-freeze-v1.json'
freeze = read(freeze_path)
assert len(freeze['files']) == 7
for r in freeze['files']:
    verify(r)
runroot = 'labs/108-image-diffusion/results/d-design-first-v1'
report = read(runroot + '/report.json')
result = read(runroot + '/result.json')
assert report['passed'] and report['checks'] == report['checks_passed'] == 40
assert len(result['checks']) == 40 and all(r['passed'] for r in result['checks'])
assert report['model_jobs_executed'] == report['training_updates_executed'] == 0
assert report['torch_imported'] is False and report['network_or_process_group'] is False
assert result['actual_model_GPU_DDP_AMP_resume_results'] is None
assert result['C_runtime_gate_satisfied'] is False
artifacts = sorted((ROOT / runroot).iterdir())
assert len(artifacts) == 8 and sum(p.stat().st_size for p in artifacts) == 134355
for r in report['files']:
    verify(r)
for name in ['D_SPEC_V1.md', 'd-profiles-v1.json', 'd-plan-v1.json', 'd-bindings-v1.json', 'd-proof-input-v1.json', 'd_verify_design.py']:
    assert (ROOT / runroot / name).read_bytes() == (ROOT / 'labs/108-image-diffusion' / name).read_bytes()

profiles = read('labs/108-image-diffusion/d-profiles-v1.json')
assert len(profiles['profiles']) == 16 and profiles['executor_implemented'] is False
for r in profiles['source_contracts']:
    verify(r)
assert profiles['diagnostic_random_streams']['timing_repeat_changes_seed'] is False
slot_count = 0
for p in profiles['profiles']:
    ranks = result['training_slot_assignments'][p['id']]
    W, m, A, G = (p[k] for k in ['world_size', 'microbatch', 'accumulation', 'global_batch'])
    assert G == W * m * A and len(ranks) == W
    slots = []
    for rank, windows in enumerate(ranks):
        assert len(windows) == A
        for micro, values in enumerate(windows):
            assert len(values) == m
            for slot in values:
                assert isinstance(slot, int) and 0 <= slot < G
                # Independent inverse lookup of saved assignments, not a verifier rerun.
                assert (slot // m) % W == rank and slot // (m * W) == micro
            slots.extend(values)
    assert len(slots) == len(set(slots)) == G and set(slots) == set(range(G))
    slot_count += len(slots)
plan = read('labs/108-image-diffusion/d-plan-v1.json')
jobs = {j['id']: j for j in plan['jobs']}
assert len(jobs) == len(plan['jobs']) == 102
assert Counter(j['group'] for j in jobs.values()) == {'D01':5,'D02':10,'D03':16,'D04':6,'D05':16,'D06':33,'D07':12,'D08':2,'D09':2}
assert not plan['executor_implemented'] and plan['actual_results'] is None
assert all(j['status'] == 'not_started' and j['actual_results'] is None for j in jobs.values())
for j in jobs.values():
    if j['group'] == 'D07':
        assert j['sampling_seed'] == 11 and j['repetitions'] == 3
        saved = result['inference_assignments'][j['id']]
        counts = Counter(i % j['world_size'] for i in range(j['sample_count']))
        assert saved['rank_slot_counts'] == [counts[r] for r in range(j['world_size'])]
        assert saved['rank_model_batch_calls_per_repeat'] == [math.ceil(counts[r] / j['per_replica_batch']) * j['nfe_per_sample'] for r in range(j['world_size'])]
    if j['group'] == 'D06':
        assert j['restart_from_task_initialization']
bindings = read('labs/108-image-diffusion/d-bindings-v1.json')
verify(bindings['B_plan'])
verify(bindings['C_plan'])
assert bindings['definition_resolved'] and bindings['runtime_satisfied'] is False
assert bindings['actual_results'] is None
assert len(bindings['full_training_aliases']) == 9
original_jobs = {j['id']:j for p in ['B_plan','C_plan'] for j in read(bindings[p]['path'])['jobs']}
alias_updates = 0
for a in bindings['full_training_aliases']:
    assert a['same_logical_run'] and a['do_not_run_twice'] and a['actual_run_id'] is None
    d, original = jobs[a['D_job']], original_jobs[a['original_job']]
    assert d['group'] == 'D06' and original['status'] == 'not_started'
    update_key, batch_key = ('optimizer_updates', 'batch') if a['original_job'].startswith('B01-') else ('updates', 'global_batch')
    assert d['training_updates'] == original[update_key]
    assert d['global_batch'] == original[batch_key]
    assert d['training_seed'] == original['training_seed']
    alias_updates += d['training_updates']
assert alias_updates == plan['totals']['aliased_updates_already_in_B_C_plans'] == 321000
assert len(bindings['C_training_bindings']) == 3
for binding in bindings['C_training_bindings']:
    assert not binding['gate_passed'] and binding['evidence'] is None
    assert all(k in jobs for k in binding['required_reports'])
    assert original_jobs[binding['C_job']]['external_gate'] == bindings['gate_name']
    assert binding['D_run_alias'] in jobs

mutable = {'HANDOFF.md', 'research/curriculum-multimodal.md', 'research/implementation-log.md',
           'research/reading/multimodal-image-diffusion-intake-design-v1.md', 'labs/108-image-diffusion/README.md'}
prior_path = 'research/image-diffusion-c-acceptance-v1.json'
prior = read(prior_path)
preserved = {r['path']: r for r in prior['files'] + prior['prior_bound_files_preserved'] if r['path'] not in mutable}
assert len(preserved) == 249
for r in preserved.values():
    verify(r)
candidate = 'research/reading/multimodal-image-diffusion-course-candidate.md'
assert (ROOT / candidate).read_bytes() == subprocess.check_output(['git','show','HEAD:' + candidate], cwd=ROOT)
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs/106-speech-generation','labs/107-video-time-evidence'], cwd=ROOT)
assert not (ROOT / 'docs/zh-cn/course/16-multimodal/image-diffusion.md').exists()
assert subprocess.run(['git','check-ignore','-q',acq['files'][0]['path']], cwd=ROOT).returncode == 0
for doc in ['labs/108-image-diffusion/D_SPEC_V1.md', 'labs/108-image-diffusion/README.md']:
    for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)', (ROOT / doc).read_text(encoding='utf-8')):
        if not link.startswith(('http:', 'https:', '#')):
            assert (ROOT / doc).parent.joinpath(link.split('#')[0]).exists(), link

note = '''## 2026-10-17：Lab108 D完整设计与有限声明核对

父b2f0f9c697ca57f3c3b34f1bb7456461be9349d4，918edc洁净，上一轮C为progress。Torch2.9.1固定d38164a545b4a4e4e0cf73ce67173f70574890b6，13件来源2134713B/2代码blob；实际选读三个文件686行、九页文档采用范围，非全库通读，无新论文/Datawhale全文。HTML选择器局部失败及随后替代阅读如实记于d-resources-v1笔记。

D_SPEC十三节23638B/SHA0ed5c02f49fa08e31e761baaeaacc528de90e51e924b3fa1e7020c5892a25c6a，16配置102作业全not_started/actual_results=null，执行器未实现。覆盖CPU/单卡/2卡/4卡、分母/累积、AMP、检查点、通信/内存/计时、激活重算、推理分工。九个D06与B/C别名去重：1569000完整训练计划更新中321000重复列入既有计划，新增1248000，均非实测。C外部门槛definition_resolved=true，runtime_satisfied=false；所需报告与同一训练别名绑定，不能以声明检查冒充通过。

dd2bc4/731b7a作者全文复读、a93575冻结前修订随机重复种子/恢复构建顺序/逐位恢复限制/新初始化。d805e9冻结七文件，4ce2a9首次有限核对exit0，40检查通过，八产物134355B；02ca96全读结果。本次接收仅核身份与已有结果、反向核保存槽位owner和D07共同seed11，未重跑程序。梯度21/5与错误19/4、41/8裁剪后都为1；给定溢出状态计数不是GradScaler实跑。无模型/进程组/GPU/训练更新。

接收读取器首次542c1e在任何维护文件写入前KeyError: updates退出：B计划字段实际是optimizer_updates，C才是updates。失败身份/行号/范围保留image-diffusion-d-acceptance-attempt1.json，随后按两种既有schema明确读取并额外核种子与global batch；没有修改冻结计划或重跑有限核对器。

七节84小节候选、正式1611/236内容+7导航、旧A/B/C/结构/DDIM/评价以及Lab106/107保持。6d1e95确认仓库PRIVATE/main；无站点build/browser、新代理、权重/图集下载、云费用或公开。本批接收见image-diffusion-d-acceptance-v1.json。下一步第8实验正文、六完整答案、交互；采用的历史资料与旧Datawhale视觉缺口须处理，再整章正式1612验收。其他多模态、17编、家族/原文精读、实际Datawhale阅读和完整首版公开范围保持，Goal active，持续私有commit/push。
'''
append('research/implementation-log.md', note)
p = ROOT / 'research/reading/multimodal-image-diffusion-intake-design-v1.md'
s = p.read_bytes().decode('utf-8')
assert s.count('截至本轮（父ce820ca2）') == 1
s = s.replace('截至本轮（父ce820ca2）', '截至本轮（父b2f0f9c6）', 1)
s = s.replace('B完整设计/原创材料、C开放实现设计/有限接口已完成；D与六题仍待闭合', 'B完整设计/原创材料、C开放实现设计/有限接口、D资源与恢复完整设计已完成；第8正文、六题、交互仍待完成', 1)
s = s.replace('D尚待闭合CPU至多GPU/累积/恢复外部门槛。', 'D完整设计与40项有限声明/算术检查见D_SPEC_V1.md、image-diffusion-d-acceptance-v1.json。C外部门槛定义已绑定，实际运行仍未通过；D102作业全未启动，执行器未实现。', 1)
s = s.replace('前述8节是完整制作范围，前三节候选只是实质进展。A参考是执行前材料，不能写成Lab108已通过；', '前述8节是完整制作范围，现有七节候选与分层实验设计属于阶段进展。A及结构/DDIM/评价有已接收的有限结果，B/C/D完整模型作业未执行，不能写成Lab108整体验收通过；', 1)
p.write_bytes(s.encode('utf-8'))
append(p.relative_to(ROOT).as_posix(), note)
p = ROOT / 'research/curriculum-multimodal.md'
s = p.read_bytes().decode('utf-8')
anchor = '> 2026-10-17 Lab108 C进展：'
assert s.count(anchor) == 1
s = s.replace(anchor, '> 2026-10-17 Lab108 D进展：CPU至多GPU完整设计已完成，16配置/102作业全未启动；40项有限声明/算术检查通过。九个B/C训练别名去重，C外部门槛定义已绑定但实际运行未通过。见image-diffusion-d-acceptance-v1.json；下一步第8正文、六完整答案、交互及采用历史资料/旧Datawhale视觉缺口，再整章正式1612。现有七节候选与站点保持。\n>\n' + anchor, 1)
p.write_bytes(s.encode('utf-8'))
p = ROOT / 'labs/108-image-diffusion/README.md'
s = p.read_bytes().decode('utf-8')
s = s.replace('下一步D补齐分布式/累积/恢复/资源门槛，再接入章节与交互。', 'D已补齐分布式/累积/恢复/资源门槛的定义，实际运行门槛仍未通过；下一步接入章节与交互。', 1)
p.write_bytes(s.encode('utf-8'))
p = ROOT / 'HANDOFF.md'
marker = '下方保留历史迁移记录。'.encode('utf-8')
suffix = p.read_bytes().split(marker, 1)[1]
assert len(suffix) == 12558
assert hashlib.sha256(suffix).hexdigest() == '1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top = '''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，Lab108 D资源设计）**：Goal active。父b2f0f9c697ca57f3c3b34f1bb7456461be9349d4，918edc洁净，上轮C是progress。七节84小节候选保持，正式1612仍无；236内容+7导航及正式1611沿用验收。
>
> **下一步**读research/image-diffusion-d-acceptance-v1.json、reading/multimodal-image-diffusion-d-resources-v1.md及labs/108-image-diffusion/D_SPEC_V1.md。A/B/C/D分层设计已齐，继续第8实验正文、六完整推导答案、交互；处理采用的2015/2019/Improved DDPM历史来源范围和旧Datawhale七图视觉缺口，再整章审校/正式1612/网站验收。不默认下载模型权重/真实图集、付费GPU或运行完整训练；不重复已接收A/B/C/结构/DDIM/评价/D有限程序、旧Lab106/107或Gloo失败。
>
> D十三节23638B/SHA0ed5c02f49fa08e31e761baaeaacc528de90e51e924b3fa1e7020c5892a25c6a，16配置102作业全not_started/actual_results=null，执行器未实现。CPU/单卡/2卡/4卡固定global batch，损失W/G或W/N；AMP成功更新时钟、精确恢复、资源/通信/重算与推理分工已定义。九个完整训练别名复用B六项/C三项，不重复运行。C gate definition_resolved=true、runtime_satisfied=false，各gate_passed=false。预执行材料保持；将来真实门槛证据另存。
>
> D来源13件2134713B，Torch2.9.1/d38164a545b4a4e4e0cf73ce67173f70574890b6两blob核对。实际源代码仅三局部686行、九页文档采用范围；无新论文/Datawhale全文。dd2bc4/731b7a作者复读，a93575修订种子重复/模型与优化器恢复顺序/DDP重建桶逐位限制/新初始化。d805e9冻结七文件，4ce2a9首轮40检查/八产物134355B，02ca96读全结果；是声明/分工/有理数与给定溢出时钟算术，不是Torch/DDP/AMP/GPU模型实跑。D06计划1569000更新中321000是B/C别名，新增1248000；诊断3736更新也未执行。
>
> C沿用image-diffusion-c-acceptance-v1.json：Diffusers0.35.2/b71269675ec1b85193107a691dd35c308e46f0a5、模型google/ddpm-cifar10-32/267b167dc01f0e4e61923ea244e8b988f84deb80。28资产5531311B、wheel703文件、22blob/11源码-wheel对应；16全文3395+9局部2401=5796行。d1bab2冻结、682f3c启动session3411/fe20cd完成18项有限库检查；一次随机初始化CPU前向35746307参数/328张量/六单头SDPA，无权重/完整链/训练/GPU。C_SPEC十节21259B/SHA9445825e2b754a6bff01997a200b18c5e071de92ca6da100ddc6442f1ab16f31，28作业未启动，完整执行器未实现；数据SHA/真实划分数/Inception权重SHA为空。
>
> C有限库反例保留：DDIM50linspace19处、333trailing1处目标错位，DDPM50trailing/fixed_large末步19仍加噪声；采用完整DDPM1000leading及DDIM100/50trailing，clip/EMA实际差异见报告。ENVIRONMENT_ADDENDUM区分旧Python3.13.7/NumPy1.26.4观测与新安装配方；官方NumPy1.26.4支持3.9—3.12，新环境CPython3.12系列并锁实际patch/wheel，旧报告不改，未安装新环境。
>
> B沿用b-acceptance-v1：13节完整设计，B1八峰8192/2048/2048点，B2原创条纹960/240/240图。6407bf冻结，a5eb8b首次22检查/22产物，1440正对照及四反例，54274/50929是参数算术；60模型/采样/恢复作业全未执行，训练器未实现。A1/U-Net/DDIM/评价有限证据沿用各acceptance；失败与原始产物保留，勿重跑。
>
> 七节候选保持114313B/SHA276e126e5d5f80223272a8fb041784785213fbe11f760b041379686f56a2770f；v6为427公式99显示/18表/26来源/5内链/零warning。正式1611保持166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2。DDPM主/补25页及DDIM22页全图文、Clean-FID15页/偏差论文12页全图文、TTUR5—7页局部按原ledger；原diffusion_utils.py未读、Qwen20/42页、旧Datawhale视觉缺口及Lab106/107失败和D114未执行状态不扩大。
>
> HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。6d1e95确认PRIVATE/main。本批无site build/browser、新代理、权重/图集/完整训练/云费用或公开。旧1503—1514独立审阅授权不外推16编。潜空间/流匹配、图像视频生成、统一多模态、17编、模型家族、原文精读、实际Datawhale阅读及整书完整公开范围不缩；持续私有commit/push，完整首版验收后才公开。

'''
p.write_bytes(top.encode('utf-8') + marker + suffix)

changed = sorted(mutable) + [
    'labs/108-image-diffusion/D_SPEC_V1.md', 'labs/108-image-diffusion/d-profiles-v1.json',
    'labs/108-image-diffusion/d-plan-v1.json', 'labs/108-image-diffusion/d-bindings-v1.json',
    'labs/108-image-diffusion/d-proof-input-v1.json', 'labs/108-image-diffusion/d_verify_design.py',
    'research/acquire-image-diffusion-d-v1.py', manifest_path, 'research/prepare-image-diffusion-d-v1.py',
    'research/record-image-diffusion-d-reading-v1.py', ledger_path,
    'research/reading/multimodal-image-diffusion-d-resources-v1.md', freeze_path,
    'research/accept-image-diffusion-d-v1.py', 'research/image-diffusion-d-acceptance-attempt1.json',
] + [p.relative_to(ROOT).as_posix() for p in artifacts]
assert len(changed) == len(set(changed)) == 28
receipt = {
    'scope': 'D complete resource/accumulation/resume design and bounded declaration arithmetic; not runtime or chapter/site acceptance',
    'created_at': datetime.now(timezone.utc).isoformat(), 'parent': parent,
    'goal_status': 'active', 'previous_goal_turn_classification': 'progress', 'published': False,
    'private_repository_evidence': '6d1e95 PRIVATE/main',
    'acceptance_reader_first_failure': ident('research/image-diffusion-d-acceptance-attempt1.json'),
    'source_manifest': ident(manifest_path), 'source_assets': 13, 'source_bytes': 2134713, 'git_blobs_verified': blobs,
    'reading_ledger': ident(ledger_path),
    'reading': {'partial_code_files': 3, 'partial_code_lines': 686, 'full_code_files': 0, 'documentation_scopes': 9, 'new_paper_Datawhale_full_readings': 0},
    'D_design': ident('labs/108-image-diffusion/D_SPEC_V1.md'),
    'author_reviews': ['dd2bc4', '731b7a'], 'prefreeze_corrections': ['4ad5de', 'a93575'],
    'freeze': ident(freeze_path), 'frozen_files_unchanged': freeze['files'],
    'finite_verifier': {'first_run_tool': '4ce2a9', 'exit_code': 0, 'checks': 40, 'files': 8, 'bytes': 134355,
                       'report': ident(runroot + '/report.json'), 'read_result_tool': '02ca96',
                       'reexecuted_by_acceptance': False, 'saved_training_slots_inverse_verified': slot_count,
                       'inference_assignments_readback_verified': 12, 'all_inference_seeds_11_asserted': True,
                       'model_jobs': 0, 'torch_or_network_or_process_group': False},
    'plan': {'file': ident('labs/108-image-diffusion/d-plan-v1.json'), 'totals': plan['totals'],
             'all_102_not_started': True, 'actual_results_null': True, 'executor_implemented': False},
    'C_binding': {'file': ident('labs/108-image-diffusion/d-bindings-v1.json'),
                  'definition_resolved': True, 'runtime_satisfied': False, 'full_training_aliases': 9},
    'candidate_unchanged': ident(candidate), 'formal1612_exists': False,
    'site_pages_inherited': {'content': 236, 'navigation': 7},
    'new_build_browser_agents_model_weights_datasets_full_training_cloud_spending': False,
    'prior_acceptance': ident(prior_path), 'prior_bound_files_preserved': list(preserved.values()),
    'handoff_history': {'bytes': len(suffix), 'sha256': hashlib.sha256(suffix).hexdigest()},
    'next': ['Section8/six complete answers/interactions', 'Adopted historical sources and existing Datawhale visual gaps',
             'Full chapter1612 acceptance/integration', 'All remaining multimodal/part17/families/guided-readings/Datawhale/full public first edition'],
    'files': [ident(p) for p in changed],
    'staged_validation': {'expected_files_with_receipt': len(changed) + 1, 'require_index_exact_bytes': True},
}
with out.open('x', encoding='utf-8') as f:
    json.dump(receipt, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps({'stage_files': len(changed) + 1, 'prior_bound_files_preserved': len(preserved),
                  'saved_slots_verified': slot_count, 'actual_read_code_lines': 686,
                  'finite_checks': 40, 'D_model_jobs_not_started': 102, 'C_runtime_gate': False, 'goal': 'active'}))
