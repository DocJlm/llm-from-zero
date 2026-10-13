"""Record completed supplement reading without rewriting the partial v1 record.

The author of the notes actually read pages 33-54 before this script was run.
Hash and coverage checks only verify artifacts; they cannot perform that reading.
No upstream program, model, tokenizer, processor, API or GPU is invoked here.
"""
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OBSERVATIONS = {
    33: 'B.1.6无跨页续文；Table7支持池/上下文分列；76.0-66.4为9.6百分点而文字写9.2；微调仍冻LM但解冻视觉并480平方输入。',
    34: 'Table8明确split和restricted条件；VQAv2文字67.3与表67.6不同；Table9对比模型检索不是Flamingo生成。',
    35: 'Tables9/10逐列读图；Flickr图到文两列未超过Florence；100万梯度计算=四源基线25万更新，标星step time为4倍芯片结果乘4。',
    36: '前后图以网页采样；C4行MSVDQA60.6与文字下降相冲突不擅改；LM共训练/视觉解冻/换数据塔分别有混杂条件。',
    37: 'Table11为NFNetF0+BERTmini小对比模型；merged/roundrobin/accumulation更新与负例不同；C节定性greedy非量化beam3。',
    38: 'D.1长VisDial32shot超2048训练长度，实际上限16；推理成本句跨41页，不能断章取线性说法。',
    39: 'Figure10九个例子实际看；容量/季节混合常识和视觉线索，作者精选不能作总体准确率。',
    40: 'Figure11八组对话含织物被先误说蔬菜再经纠正；人情绪/模型Stroop自述不是核定事实或机制实验；隐藏三图prompt已另读。',
    41: 'Figure12六组逐帧视频看过；复用prompt KV才有文中线性条件，否则有平方项；task location是讨论非普遍定理。',
    42: 'Figure13三类失败：违背像素、无关问题、不可判定强猜；光流/音频/规模规律为当时未来方向。',
    43: '无障碍和模型复用潜力不代表零训练成本；原LM偏差可继承；作者研究用途限制作为材料而非项目指令。',
    44: 'Table12单模型逐样本双侧不等方差t检验；最低p=.25不证明无偏差，CIDEr尺度和显示舍入须分开；未调用PerspectiveAPI。',
    45: '模型卡起始March2022/研究用途/英语范围；文字解释不是因果忠实性证据。',
    46: '模型卡32k SentencePiece、18基准与16多模态的6项胜出；未多次训练/未查交叉偏差；未给精确processor常数。',
    47: 'Table13结束及M3W表起始；43.3M文档/185M图/182GB文字单位分别记，无人工标签不等于无自监督目标。',
    48: 'M3W文档内冗余/随机划分，2021采集不按创作日过滤；清洗软件未公开，非无重复或无个人信息证明。',
    49: 'M3W表结束：静态会陈旧、英语为主、不外部分发；历史数据不可自动当开放下载资源。',
    50: 'LTIP312M图文对与重复风险，self-contained指作者持有数据；不是开放许可或本地已下载。',
    51: 'LTIP表续：自动去部分日期地点、无公开处理软件/分发；不要将该处理泛化至所有证据任务。',
    52: 'VTP27M视频文对，不是27M单帧；重复可能、随机划分和压缩视频单位分开。',
    53: 'VTP表结束，2021采集不限定创建时间；G图像署名开头实际读，数据和软件不公开。',
    54: 'G剩余全部署名已读，多个来源/许可不统一；原图未进入docs/labs，后续教学图采用原创素材。',
}
TEXT_TOOLS = [(33, 35, '0cd5b5'), (36, 38, '10a951'), (39, 42, '32484f'),
              (43, 46, 'c2110c'), (47, 50, '55a6ca'), (51, 54, 'df827b')]


def identity(path):
    path = ROOT / path
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw),
                sha256=hashlib.sha256(raw).hexdigest())


def check(item):
    assert identity(item['path']) == item, item['path']


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def save(path, obj):
    with (ROOT / path).open('x', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


def main():
    ledger_path = 'research/reading/multimodal-flamingo-supplement-v2-ledger.json'
    acceptance_path = 'research/multimodal-flamingo-source-acceptance-v1.json'
    assert not (ROOT / ledger_path).exists() and not (ROOT / acceptance_path).exists()
    manifest_path = 'research/manifests/multimodal-flamingo-primary-v1.json'
    main_ledger_path = 'research/reading/multimodal-flamingo-main-v1-ledger.json'
    previous_ledger_path = 'research/reading/multimodal-flamingo-supplement-v1-ledger.json'
    duplicate_path = 'research/manifests/multimodal-flamingo-duplicate-pages-v1.json'
    previous_acceptance_path = 'research/multimodal-flamingo-reading-acceptance-v1.json'
    manifest = read_json(manifest_path)
    previous = read_json(previous_ledger_path)
    main_ledger = read_json(main_ledger_path)
    duplicates = read_json(duplicate_path)
    previous_acceptance = read_json(previous_acceptance_path)
    assert previous['full_supplement_read'] is False
    assert previous_acceptance['full_supplement_read'] is False
    assert previous['heading_index_only_pages'] == list(range(33, 55))
    assert [r['page'] for r in previous['newly_read_pages']] == list(range(22, 33))
    assert [r['page'] for r in main_ledger['pages']] == list(range(1, 22))
    assert [r['supplement_page'] for r in duplicates['rows']] == list(range(1, 22))
    assert set(OBSERVATIONS) == set(range(33, 55))
    for group in ['records', 'notes', 'scripts']:
        for item in previous_acceptance[group]:
            check(item)
    check(previous_acceptance['source_manifest'])
    asset_checks = 0
    for paper in manifest['papers']:
        check(paper['pdf']); asset_checks += 1
        for kind in ['texts', 'images']:
            assert [r['page'] for r in paper[kind]] == list(range(1, paper['page_count'] + 1))
            for item in paper[kind]:
                check(item['identity']); asset_checks += 1
    assert asset_checks == 152
    supplement = next(p for p in manifest['papers'] if p['page_count'] == 54)
    rows = []
    for n, observation in OBSERVATIONS.items():
        rows.append(dict(page=n, text=supplement['texts'][n - 1]['identity'],
                         image=supplement['images'][n - 1]['identity'],
                         status='full_extracted_text_and_page_image_actually_read',
                         text_tool=next(t for start, end, t in TEXT_TOOLS if start <= n <= end),
                         image_tool='view_image local150dpi original detail actual page viewed',
                         observation=observation))
    notes = ['research/reading/multimodal-flamingo-main-v1.md',
             'research/reading/multimodal-flamingo-supplement-v1.md',
             'research/reading/multimodal-flamingo-supplement-v2.md']
    scripts = ['research/acquire-flamingo-primary-v1.py', 'research/record-flamingo-reading-v1.py',
               'research/record-flamingo-reading-v2.py']
    for p in scripts:
        ast.parse((ROOT / p).read_text(encoding='utf-8'), filename=p)
    save(ledger_path, dict(date='2026-10-13', status='all_supplement_content_read_with_21_duplicate_pages_mapped',
                          pdf=supplement['pdf'], previous_partial_record=identity(previous_ledger_path),
                          main_reading=identity(main_ledger_path), duplicate_mapping=identity(duplicate_path),
                          inherited_appendix_pages=list(range(22, 33)), newly_read_pages=rows,
                          duplicate_content_pages_mapped=list(range(1, 22)),
                          all_appendix_pages_fully_read=list(range(22, 55)),
                          heading_index_only_pages=[], unread_page_images=[], next_page_to_read=None,
                          figures_newly_read=[10, 11, 12, 13], tables_newly_read=list(range(7, 17)),
                          section_scope='A-G complete via v1 and v2; B.1.6 ends on32, B.2 starts33',
                          full_supplement_read=True, notes=identity(notes[-1]),
                          upstream_code_read=False, upstream_code_executed=False,
                          unique_datawhale_full_reads_added=0))
    acceptance = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                      status='full_primary_paper_and_appendix_reading_accepted_with_runtime_and_chapter_pending',
                      acquired_pdf_page_total=75, acquired_asset_identities_verified=asset_checks,
                      main_pages_fully_read=21, appendix_pages_fully_read=33,
                      newly_read_unique_pages_this_batch=22, unique_content_pages_read=54,
                      duplicate_content_pages_mapped=21, byte_identical_duplicate_pages=13,
                      visual_variant_duplicate_pages_viewed=8,
                      supplement_unread_body_pages=[], full_supplement_read=True,
                      all_figures_read=list(range(1, 14)), all_tables_read=list(range(1, 17)),
                      reference_entries_read=155, cited_works_full_read_inferred=False,
                      source_manifest=identity(manifest_path),
                      prior_partial_acceptance_preserved=identity(previous_acceptance_path),
                      records=[identity(p) for p in [main_ledger_path, previous_ledger_path, duplicate_path, ledger_path]],
                      notes=[identity(p) for p in notes], scripts=[identity(p) for p in scripts],
                      adopted=['64-latent resampler; KV includes visual features and current latents',
                               'two separate tanh gates with zero initialization on added cross-attention and FFW',
                               'inference direct previous-image access with indirect historical text path',
                               'per-webpage previous-or-next image augmentation during M3W training',
                               'frozen-backbone gradient paths distinguished from weight updates',
                               'pretraining, few-shot inference and supervised fine-tuning protocols kept separate'],
                      unresolved_source_differences=['Table1 caption7 versus body/model card6 tasks',
                                                    'Table7 displayed76.0-66.4=9.6 versus prose9.2',
                                                    'Table8 VQAv2 32shot67.6 versus prose67.3',
                                                    'Table10 C4 MSVDQA60.6 versus prose describing a decrease',
                                                    'Table12 rounded displayed subtraction versus reported difference'],
                      pending=['complete original 1604/Lab100 input-label-shape-mask-gradient contract',
                               'CPU to multiGPU experiment designs and necessary original numeric checks',
                               'adopt real checkpoints/processors/tokenizers only under separately fixed protocols',
                               'full chapter prose, integration, browser QA and independent16xx review'],
                      original_author_code='proprietary per paper; no public reproduction substituted',
                      models_executed=0, upstream_code_executed=False, cloud_gpu_or_api_used=False,
                      unique_datawhale_full_reads_added=0,
                      whole_goal='active original full scope; private backup only')
    save(acceptance_path, acceptance)
    print(json.dumps(dict(acceptance=identity(acceptance_path), asset_identities_checked=asset_checks,
                         syntax_checked=len(scripts), newly_read_pages=22, unique_content_pages=54,
                         full_supplement_read=True, old_partial_record_preserved=True), ensure_ascii=False))


if __name__ == '__main__':
    main()
