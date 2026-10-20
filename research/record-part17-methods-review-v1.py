"""Record the explicitly completed reading scopes, not infer reading from files."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/part17-methods-review-v1'
MANIFEST = ROOT / 'research/manifests/part17-methods-review-primary-v1.json'
assert not MANIFEST.exists()

def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))

def save(path, data):
    (ROOT / path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def identity(path):
    raw = (ROOT / path).read_bytes()
    return dict(path=path, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())

old_manifests = [
    'adaptation-primary-lora-v2.json', 'replication-target-sources-v1.json',
    'research-methods-intake-v1.json', 'controlled-comparisons-sources-v1.json',
    'failure-evidence-sources-v1.json', 'failure-evidence-adopted-v1.json',
    'research-records-sources-v1.json', 'research-reporting-primary-v1.json',
    'evaluation-uncertainty-primary.json'
]
expected = {}
def register(obj, source):
    if isinstance(obj, dict):
        if all(k in obj for k in ('path', 'bytes', 'sha256')):
            entry = {k: obj[k] for k in ('path', 'bytes', 'sha256')}
            if entry['path'] in expected:
                assert expected[entry['path']]['identity'] == entry
            else:
                expected[entry['path']] = dict(identity=entry, manifest=source)
        for child in obj.values():
            register(child, source)
    elif isinstance(obj, list):
        for child in obj:
            register(child, source)
for name in old_manifests:
    path = 'research/manifests/' + name
    register(load(path), path)

def evidence(path, scope, mode='text'):
    row = identity(path)
    row.update(actual_scope=scope, mode=mode, upstream_snapshot_committed=False)
    if path in expected:
        assert identity(path) == expected[path]['identity'], path
        row['matches_prior_manifest'] = expected[path]['manifest']
    else:
        row['matches_prior_manifest'] = None
        row['identity_note'] = 'current SHA recorded; no path-keyed historical receipt matched by this recorder'
    return row

def pages(prefix, nums, digits=2, suffix='.txt', scope='whole extracted page text'):
    return [evidence(prefix + f'/page-{n:0{digits}d}' + suffix, scope) for n in nums]

sources = []
def add(name, url, file, reading, observation):
    sources.append(dict(name=name, url=url, source=evidence(file, 'identity only; reading scope in reading entries', 'source_identity'),
        reading=reading, technical_observation=observation, new_full_paper_credit=False))

lora = '.references/adaptation-primary/lora-v2'
add('LoRA v2', 'https://arxiv.org/abs/2106.09685v2', lora + '/source.pdf',
    pages(lora, [4, 5, 10, 23, 24], 3) +
    [evidence(lora + '/page-001.txt', 'first 60 lines only')] +
    [evidence(lora + f'/page-{p:03d}.png', 'actually viewed whole page image', 'image_viewed') for p in [10, 23, 24]],
    'Table5 is GPT-3 175B; Table15 labels the MultiNLI column MNLI-m. Footnote5 rates use different denominators for throughput increase and fixed-work time reduction. AppendixG printed final equality fails the two taught limiting examples; no inference about unpublished analysis code. Paper Gaussian A initialization is distinct from fixed loralib Kaiming initialization.')
add('Fixed loralib Linear', 'https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/layers.py',
    '.references/adaptation-primary/microsoft/LoRA/loralib/layers.py',
    [evidence('.references/adaptation-primary/microsoft/LoRA/loralib/layers.py', 'L12-31 and L90-153')],
    'Actual A initialization is Kaiming uniform and B is zero; a nearby comment reverses the names. merged flag prevents repeated addition/subtraction; train toggles mode without an optimizer step and has no explicit return. No upstream execution this review.')
pineau = '.references/research-methods/pineau-2021'
add('Pineau JMLR2021', 'https://jmlr.org/papers/volume22/20-303/20-303.pdf', pineau + '/paper.pdf',
    pages(pineau, [4, 7, 10, 12, 13]) + [evidence(pineau + '/page-04.png', 'actually viewed whole page image', 'image_viewed')],
    'Four terminology cells are this paper\'s operational definitions. Reusing code can retain an error; reproduction can target methods, results or claims. Code/checklist associations with review scores are observational, not a causal demonstration of scientific quality.')
bouthillier = '.references/evaluation-uncertainty/bouthillier-mlsys2021'
add('Bouthillier MLSys2021', 'https://proceedings.mlsys.org/paper_files/paper/2021/hash/0184b0cd3cfb185989f858a1d9f5c1eb-Abstract.html',
    bouthillier + '/paper.pdf', pages(bouthillier, [2, 3, 14]) + [evidence(bouthillier + '/page-10.txt', 'first 52 lines only')],
    'Sampling, optimization and hyperparameter selection are distinct variance sources. A fixed seed does not remove all numerical variability. No page images newly viewed; historical CUDA settings are not current installation advice.')
lakens = '.references/research-methods/failure-evidence-v1'
add('Lakens2017', 'https://pure.tue.nl/ws/portalfiles/portal/80918653/lakeequi2017.pdf', lakens + '/lakens-2017.pdf',
    pages(lakens, [3, 7], suffix='-reading.txt') + [evidence(lakens + '/page-03.png', 'actually viewed physical page3 / journal356', 'image_viewed')],
    'A nonsignificant difference alone is not equivalence. TOST uses two one-sided bounds and a predefined meaningful margin; the taught normal known-SE calculation is an authored conditional example, not a reanalysis of paper data. Only these pages reread.')
controlled = '.references/research-methods/controlled-comparisons-v1'
for name, filename, url, observation in [
    ('NIST full factorial', 'nist-factorial.html', 'https://www.itl.nist.gov/div898/handbook/pri/section3/pri3331.htm',
     'All combinations identify interaction contrasts; standard matrix order is not randomized execution order. Orthogonal design columns alone do not guarantee uncorrelated estimators under arbitrary unequal error variances.'),
    ('NIST blocking', 'nist-blocks.html', 'https://www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm',
     'Compare treatment conditions within the same nuisance block. A run background block does not redefine the independent parent unit or turn related questions into independent samples.')
]:
    add(name, url, controlled + '/' + filename,
        [evidence(controlled + '/' + filename, 'complete visible text/table extraction; graphics not opened')], observation)
add('Python3.13 random', 'https://docs.python.org/3.13/library/random.html', controlled + '/python-random.html',
    [evidence(controlled + '/python-random.html', 'selected hidden instance, Random separate state, getstate and setstate descriptions')],
    'Separate generator objects isolate mutable state; identical seeds plus different draw counts shift correspondence. The nine audit draws demonstrate finite sequence behavior, not probabilistic independence.')
add('Python3.13 statistics', 'https://docs.python.org/3.13/library/statistics.html', lakens + '/python-statistics.html',
    [evidence(lakens + '/python-statistics.html', 'NormalDist constructor, cdf(x) and inv_cdf(p) definitions only')],
    'NormalDist describes a chosen normal distribution; cdf/inv_cdf arithmetic does not establish sampling-model assumptions. The audit uses a separate Decimal integral series and bisection.')
replication = '.references/research-methods/replication-target-v1'
for name, filename, url, scope, observation in [
    ('PyTorch2.9.1 randomness', 'randomness.rst.txt', 'https://raw.githubusercontent.com/pytorch/pytorch/v2.9.1/docs/source/notes/randomness.rst',
     'first 68 lines', 'Fixed seeds do not guarantee matching outputs across releases, platforms or devices; deterministic choices can have performance costs.'),
    ('PyTorch2.9.1 numerical accuracy', 'numerical_accuracy.rst.txt', 'https://raw.githubusercontent.com/pytorch/pytorch/v2.9.1/docs/source/notes/numerical_accuracy.rst',
     'first 62 lines', 'Adopt floating non-associativity and batched-versus-slice caveat. The shown A.sum(-1)[0] versus A[:,0].sum() expression compares different axes; this example is not used in the book and is not treated as evidence of rounding error.'),
    ('Installed PyTorch module snapshot', 'installed-module.py', 'https://github.com/pytorch/pytorch/blob/v2.9.1/torch/nn/modules/module.py',
     'L2894-2910 eval only', 'eval delegates its return to self.train(False); the fixed loralib override returns None. Snapshot is the previously retained installed source, not fetched from this URL during this review.'),
    ('Installed PyTorch comparison snapshot', 'installed-comparison.py', 'https://github.com/pytorch/pytorch/blob/v2.9.1/torch/testing/_comparison.py',
     'L1317-1382 assert_close docstring', 'Expected-reference tolerance is asymmetric; dtype checks and NaN behavior matter. The book adds a finite-value guard. No new Torch imports or execution.')
]:
    add(name, url, replication + '/' + filename, [evidence(replication + '/' + filename, scope)], observation)
records = '.references/research-methods/research-records-v1'
add('W3C PROV overview', 'https://www.w3.org/TR/2013/NOTE-prov-overview-20130430/', records + '/prov-overview.html',
    [evidence(records + '/prov-overview.txt', 'first 10400 characters; abstract, introduction, roadmap and part of additional information, not full appendix')],
    'Entities, activities, attribution and derivation help connect artifacts to runs. The small teaching packet is not a PROV conformance implementation; hashes bind bytes rather than scientific truth.')

manifest = dict(date='2026-10-21', scope='actual selected source rereading for methods1701-1706; historical snapshots remain ignored',
    sources=sources, new_full_paper_reads=0, new_datawhale_full_reads=0,
    inherited_reading=[dict(source='NeurIPS checklist',
        prior_manifest='research/manifests/research-reporting-primary-v1.json',
        prior_note='research/reading/research-reporting-intake-v1.md',
        actual_prior_scope='introduction, items1-8 and12-13; methods chapters adopt4-6/8',
        new_reading_claim=False)],
    live_metadata_check=dict(url='https://arxiv.org/abs/2106.09685v2',
        observation='official metadata confirms v2 2021-10-16; additions include baselines, GLUE and latency; no new PDF download',
        tool_evidence='turn923view0', full_paper_read=False),
    new_upstream_snapshots_committed=False, external_independent_reviewer=False)
save('research/manifests/part17-methods-review-primary-v1.json', manifest)

comments = [
    '研究对象、干预、比较单位和失败分母贯穿例题；3/8逐题差与1/3父材料平均回答不同问题，未运行项边界不是置信区间。',
    '区分作者报告、算术、静态代码与执行；补明表5的GPT-3 175B和表15的MNLI-m，点差不升级为显著性或普遍排名。',
    '复现目标是固定线性层状态变换；45个存档状态与18个错误参照敏感性对照已另算，训练模式不是优化步骤，精度差不要求逐位相等。',
    '四格完整对比避免把删除式消融相加；逐题和父材料估计对象不同，交互依赖指标尺度，固定seed不等于同一随机抽样位置。',
    '执行失败、无显著差异、等效和实际有害分开；已知SE正态假设下五例的10区间15尾概率独立核算，不推广为实际模型置信结论。',
    '来源链、文件字节和资源账目是不同证据；内部一致的改包仍可违背事先摘要，设备秒/覆盖并集/首末跨度不可互换。'
]
ledger = load('research/part17-methods-review-v1/course-reading-v1.json')
for row, observation in zip(ledger['files'], comments, strict=True):
    row['technical_audit_status'] = 'bounded_review_complete'
    row['technical_observation'] = observation
    row['current_identity'] = identity(row['path'])
    row['numeric_check'] = 'research/part17-methods-review-v1/numerical-v2/report.json'
    row['source_reading_scope'] = 'research/manifests/part17-methods-review-primary-v1.json'
ledger['scope'] = 'full six course bodies/exercises read; bounded adopted-claim review complete; not entire part17 or book acceptance'
save('research/part17-methods-review-v1/course-reading-v1.json', ledger)

labs = ['research-question', 'evidence-reading', 'replication-target', 'controlled-comparisons', 'failure-evidence', 'research-records']
programs = ['summarize_v1.py', 'check_arithmetic_v1.py', 'replicate_v1.py', 'compare_v1.py', 'interpret_v1.py', 'record_packet_v1.py']
entries = []
for number, slug, program, observation in zip(range(115, 121), labs, programs, comments, strict=True):
    for path, scope in [
        (f'docs/zh-cn/labs/{slug}.md', 'whole formal lab page, seven sections'),
        (f'labs/{number}-{slug}/README.md', 'whole README'),
        (f'labs/{number}-{slug}/{program}', 'whole program source; not reexecuted during this review')
    ]:
        entries.append(dict(**identity(path), reading_scope=scope, technical_observation=observation))
for filename, observation in [
    ('oracle_v1.py', '独立预期值与容差逻辑逐段读过；本批Fraction复算不导入它。'),
    ('fetch_source_v1.py', '固定commit仅下载两件公开原件，SHA匹配后才写入，新目录拒绝覆盖；本批只读，没有执行下载。')
]:
    entries.append(dict(**identity('labs/117-replication-target/' + filename), reading_scope='whole program source', technical_observation=observation))
save('research/part17-methods-review-v1/companion-reading-v1.json', dict(files=entries, external_independent_reviewer=False,
    scope='six formal labs, six READMEs and eight core/helper programs actually read; not all files in each lab folder'))
print(json.dumps(dict(primary_sources=len(sources), companion_files=len(entries), course_files=len(ledger['files']),
    source_files=sum(1 + len(s['reading']) for s in sources)), ensure_ascii=False))
