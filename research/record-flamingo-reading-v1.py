"""Record actual main-paper reading, duplicate mapping, and partial appendix reading.

File checks do not perform reading. Pages33-54 of the supplement remain unread
beyond a first-lines navigation index, even though all acquired assets are hashed.
"""
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]
MAIN = {
    1: '原始DeepMind Flamingo摘要；少样本任务适配不等于仅用少量样本训练整个系统。',
    2: 'Figure1全部示例和四组对话实际看过；定性成功不等于每细节已核，不独立从人脸推身份。',
    3: 'Figure2纵轴相对FT SotA可超过100，非原始准确率；缺RareAct可比FT基线。',
    4: 'Figure3视觉重采样后在语言层间注入；条件图片索引与文字索引分开，不是输入向量替换。',
    5: 'Figure4双tanh门伪代码读过；NFNet网格和64重采样位置，门零初始化不等于永久零梯度。',
    6: '直接cross-attention看最近前图，历史语言状态可间接携带旧图；数据权重不是原始样本占比。',
    7: 'Table1图注7任务与正文6不一致；零样本生成有2文字示例，5DEV/11保留任务分开。',
    8: 'Table2有监督微调会解冻视觉；Table3小3B短程4shot归一化指标/耗时非最大模型实测。',
    9: '1.74到1.02秒不等于耗时减少66%；消融差值是归一化分数点，不能当通用因果规律。',
    10: '长序列、幻觉、分类弱项和示例敏感性已述；没有因为生成解释就证明内部因果依据。',
    11: '参考1-15全文读，ReZero/NFNet/DETR等仅提供追索，不计被引全文。',
    12: '参考16-30全文读，语言/视觉和数据表作品不自动扩成项目全面审计。',
    13: '参考31-48全文读，Perceiver/Chinchilla/训练工具文献定位，非其代码运行证据。',
    14: '参考49-65全文读，ALIGN/BLIP/检索与指标来源分别定位。',
    15: '参考66-83全文读，遗忘/示例选择/模型卡/长度外推只作引用范围。',
    16: '参考84-95起始全文读，CLIP/Gopher/T5/ZeRO等，不据条目推导实现已核。',
    17: '参考95续-111起始全文读，数据/系统/评测来源不等于材料当前可用。',
    18: '参考111续-125全文读，任务和语言方法文献读过条目而非正文。',
    19: '参考126-140全文读，视觉QA/时序任务和社会风险来源保持独立。',
    20: '参考141-155全文读完，完整155条仍不是155篇全文阅读。',
    21: '作者checklist披露代码/数据专有、无多训练误差条；1536TPU/15天仅作者运行报告。',
}
APPENDIX = {
    22: 'A-G目录导航实际读；不能把目录当后面全篇通读。',
    23: 'Figure5完整伪代码包含视觉和latent共同K/V；图画5个仅示意，实际64；只加时间编码不等于无空间信息。',
    24: 'Figure6绝对门值不能推因果贡献；Figure7 phi=0无图，最近前图直接边与历史文字间接边分开。',
    25: 'Table4三尺寸新增层数24/10/12与冻结层24/40/80；Figure8支持prompt与梯度训练不同。',
    26: 'Figure9 N图与T帧分开；开放zero-shot有2文字例，RICES排序/6排列平均log likelihood不是平均概率。',
    27: 'M3W每网页以p_next=.5选前/后图训练对应，和推理不同；去重全部的概括须读下一页限定。',
    28: 'A.3.4只部分数据/基准去重，M3W125确切重复报告和VTP不去重；Table5组件参数不可重复加。',
    29: '320对288分辨率；视频训练8帧1FPS/推理30帧3FPS；数据权重/FP32参数BF16激活和TPU成本分开。',
    30: '基础视觉对比两方向求和且有label smoothing，与常见CLIP平均差尺度；16多模态另加2分类。',
    31: 'Table6完整18项不同指标；四划分、支持池2048与prompt32shot不能互换。',
    32: 'HatefulMemes额外给OCR而TextVQA不给；B.1.6提示只读到本页，不能声称后续已完整。',
}
MAIN_TOOLS = [(1, 3, '9e6fa1'), (4, 7, '63847e'), (8, 10, '5f6329'),
              (11, 14, '1ee63d'), (15, 18, '3f77c8'), (19, 21, 'e1dfb1')]
APPENDIX_TOOLS = [(22, 25, 'dceb16'), (26, 29, '0ebd64'), (30, 32, '737909')]
VARIANT_IMAGES_VIEWED = {2, 5, 6, 7, 8, 9, 10, 21}


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def check(item):
    path = ROOT / item['path']
    assert identity(path) == item, item['path']
    return path


def save(path, payload):
    with (ROOT / path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(payload, ensure_ascii=False, indent=2) + '\n')


def row(paper, number, observation, tools):
    chunk = next(chunk for start, end, chunk in tools if start <= number <= end)
    return dict(page=number, text=paper['texts'][number-1]['identity'], image=paper['images'][number-1]['identity'],
                status='text_and_page_image_read', text_tool=chunk,
                image_tool='view_image local150dpi original detail actual page viewed', observation=observation)


def main():
    manifest_path = 'research/manifests/multimodal-flamingo-primary-v1.json'
    outputs = ['research/reading/multimodal-flamingo-main-v1-ledger.json',
               'research/manifests/multimodal-flamingo-duplicate-pages-v1.json',
               'research/reading/multimodal-flamingo-supplement-v1-ledger.json',
               'research/multimodal-flamingo-reading-acceptance-v1.json']
    assert not any((ROOT / p).exists() for p in outputs), 'preserve existing records'
    manifest = json.loads((ROOT / manifest_path).read_text(encoding='utf-8'))
    main_paper, supplement = manifest['papers']
    assert (main_paper['name'], main_paper['page_count']) == ('main', 21)
    assert (supplement['name'], supplement['page_count']) == ('supplement', 54)
    assert set(MAIN) == set(range(1, 22)) and set(APPENDIX) == set(range(22, 33))
    asset_checks = 0
    for paper in [main_paper, supplement]:
        check(paper['pdf']); asset_checks += 1
        for kind in ['texts', 'images']:
            assert [r['page'] for r in paper[kind]] == list(range(1, paper['page_count']+1))
            for item in paper[kind]:
                check(item['identity']); asset_checks += 1
    assert asset_checks == 152
    save(outputs[0], dict(status='all21main_pages_text_and_images_read', date='2026-10-13',
                          pdf=main_paper['pdf'], pages=[row(main_paper, n, obs, MAIN_TOOLS) for n, obs in MAIN.items()],
                          figures_read=[1, 2, 3, 4], tables_read=[1, 2, 3], references_read=list(range(1, 156)),
                          checklist_read=True, cited_works_full_read_inferred=False,
                          upstream_code_executed=False, unique_datawhale_full_reads_added=0))
    duplicate_rows = []
    for n in range(1, 22):
        a, b = main_paper['texts'][n-1]['identity'], supplement['texts'][n-1]['identity']
        at = (ROOT / a['path']).read_text(encoding='utf-8')
        bt = (ROOT / b['path']).read_text(encoding='utf-8')
        ai, bi = main_paper['images'][n-1]['identity'], supplement['images'][n-1]['identity']
        text_exact, image_exact = a['sha256'] == b['sha256'], ai['sha256'] == bi['sha256']
        assert re.sub(r'\s+', '', at) == re.sub(r'\s+', '', bt)
        assert image_exact == (n not in VARIANT_IMAGES_VIEWED)
        assert text_exact == image_exact
        duplicate_rows.append(dict(main_page=n, supplement_page=n, main_text=a, supplement_text=b,
                                   main_image=ai, supplement_image=bi, text_bytes_identical=text_exact,
                                   image_bytes_identical=image_exact, nonwhitespace_text_identical=True,
                                   supplement_variant_image_actually_viewed=not image_exact,
                                   reading_mapping='reuse identical main page' if image_exact else 'main text plus inspected whitespace diff and separately viewed supplementary page image',
                                   new_unique_content_page=False))
    save(outputs[1], dict(status='21duplicate_content_pages_mapped_13byte_identical_8visual_variants_viewed',
                          source_manifest=identity(ROOT / manifest_path), rows=duplicate_rows,
                          tools=['72b610', '8bd56c', '47ed35', 'view_image variant pages in two batches'],
                          incidents=['72b610 GBK stdout failed after emitting comparison; no page-body reading inferred',
                                     '8bd56c diff output truncated; page21 diff inspected in47ed35; all8 variant images viewed']))
    appendix_rows = [row(supplement, n, obs, APPENDIX_TOOLS) for n, obs in APPENDIX.items()]
    save(outputs[2], dict(status='partial_supplement_1to21_mapped_22to32_read_33to54_index_only',
                          date='2026-10-13', pdf=supplement['pdf'], duplicate_mapping=identity(ROOT / outputs[1]),
                          newly_read_pages=appendix_rows, figures_newly_read=[5, 6, 7, 8, 9], tables_newly_read=[4, 5, 6],
                          heading_index_only_pages=list(range(33, 55)), index_scope='first four nonempty extracted lines per page; not body reading',
                          unread_page_images=list(range(33, 55)), next_page_to_read=33,
                          section_scope='Appendix overview, A complete, B.1 through physical page32; B.1.6 continuation not yet checked',
                          full_supplement_read=False, upstream_code_executed=False, unique_datawhale_full_reads_added=0))
    scripts = ['research/acquire-flamingo-primary-v1.py', 'research/record-flamingo-reading-v1.py']
    for p in scripts:
        ast.parse((ROOT / p).read_text(encoding='utf-8'), filename=p)
    notes = ['research/reading/multimodal-flamingo-main-v1.md', 'research/reading/multimodal-flamingo-supplement-v1.md']
    acceptance = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                      status='main_full_and_appendix_partial_reading_accepted_not_full_source_adoption',
                      acquired_pdf_page_total=75, acquired_asset_identities_verified=asset_checks,
                      main_pages_fully_read=21, new_appendix_pages_fully_read=11, unique_content_pages_read=32,
                      duplicate_content_pages_mapped=21, byte_identical_duplicate_pages=13, visual_variant_pages_viewed=8,
                      supplement_unread_body_pages=list(range(33, 55)), full_supplement_read=False,
                      source_manifest=identity(ROOT / manifest_path), records=[identity(ROOT / p) for p in outputs[:3]],
                      notes=[identity(ROOT / p) for p in notes], scripts=[identity(ROOT / p) for p in scripts],
                      adopted_provisional=['64 latent outputs and latent-inclusive resampler KV',
                                           'gated visual cross attention inserted between frozen language blocks',
                                           'inference recent-image visibility versus training previous/next image augmentation',
                                           'zero-shot text-example protocol and partial dataset decontamination scope'],
                      pending=['continue supplement33-54 including remaining dialogue prompt, experiments and discussion',
                               'model card, datasheets and image attribution full reading',
                               '1604 input/label/mask/gradient contract and CPU to multiGPU experiment designs',
                               'numeric/runtime validation, full prose, integration and browser QA',
                               'independent16xx review not started'],
                      models_executed=0, upstream_code_executed=False, cloud_gpu_or_api_used=False,
                      unique_datawhale_full_reads_added=0, whole_goal='active original full scope; private backup only')
    save(outputs[3], acceptance)
    print(json.dumps(dict(acceptance=identity(ROOT / outputs[3]), main_read=21, new_appendix_read=11,
                         duplicate_mapped=21, unique_content_pages_read=32, next_page=33,
                         asset_identities_checked=asset_checks, full_supplement_read=False), ensure_ascii=False))


if __name__ == '__main__':
    main()
