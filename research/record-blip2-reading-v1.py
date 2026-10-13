"""Record completed manual BLIP-2 reading and check preserved file identities.

Observations were written after the actual reading. Validation is not reading,
model execution, independent review, or chapter acceptance.
"""
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    1: 'Figure1两阶段借用冻结视觉/语言模型；188M可训练参数不等于总参数，54倍不等于推理速度。',
    2: '固定查询输出数不等于分辨率无关的计算量；模块化路线与全模型训练范围分开。',
    3: 'Figure2三种Q/T掩码；ITC跨query取max，ITM平均两类logits，ITG query不看文字而文字看query。',
    4: 'Figure3 OPT前缀与FlanT5 encoder/decoder分开；129M数据/每图10合成选2；beta重复写β1待配置核。',
    5: 'Figure4全部12组定性对话已从页图读；图片事实、背景知识、建议、创作不能统一当已核真值。',
    6: 'Table1/2可训练参数口径不同；65.0对56.3差8.7百分点；GQA44.4到44.2反驳每任务单调增益。',
    7: 'Figure5是条件化系统VQA变化，非冻结OPT权重被更新；Table3/4下游微调视觉塔，保留LLM冻结。',
    8: 'Table5/6检索不需要LLM，先COCO微调再Flickr零样本迁移；ITM重排与双塔缓存成本不同。',
    9: '参考条目第一段读完，基础模型/数据/目标是后续定位，不增加被引全文阅读计数。',
    10: '参考条目继续覆盖BLIP、CLIP、LAION、OFA、CoCa等；不以书目替代这些作品正文通读。',
    11: '参考末页四项读完，包含Florence/LiT/VinVL/OPT；不拓展成无关模型全审计。',
    12: 'Table7/8/9各自364/490/364和不同beta/层LR衰减；Figure6错误示例，不独立识别人脸或补推型号。',
    13: 'Figure7问题同时进Q-Former与LLM；视觉雪花与§4.3微调视觉塔的文字不一致，保留待配置核。',
}
TEXT_READS = [(1, 4, 'b2fc0f'), (5, 8, '8ddf16'), (9, 11, '218383'), (12, 13, 'cd0d22')]
CODE = {
    'projects/blip2/README.md': ('db5c5b', '正式模型名blip2_t5与例中blip_t5有差异，CPU设备分支不是运行验证。'),
    'LICENSE.txt': ('db5c5b', 'BSD3Clause条款和来源要求已读，不能把项目许可推广到全部数据/基础权重。'),
    'requirements.txt': ('db5c5b', 'Transformers/Torch是下界而非完整固定环境，未安装。'),
    'lavis/models/blip2_models/blip2.py': ('7e487a', 'BERT查询参数、EVA+独立LN；检索max后加正类ITM logit重排，不是平均概率。'),
    'lavis/models/blip2_models/blip2_qformer.py': ('7e487a', 'ITC双向max/温度/平滑，ITM按概率负采样3B，ITG用query-only缓存；freeze_vit初期未关闭参数梯度。'),
    'lavis/models/blip2_models/blip2_opt.py': ('e38d90', '删Qformer文字模块；视觉标签-100，冻结OPT但保留上游输入梯度；换行停止标记/自定义query_embeds接口。'),
    'lavis/models/blip2_models/blip2_t5.py': ('e38d90', '删文字模块并冻BF16 T5；text_input进encoder，text_output做labels；不在此切分前后缀，长度字段静态不一致。'),
    'lavis/configs/models/blip2/blip2_pretrain.yaml': ('db5c5b', '224/32query/视觉freeze_vit True；配置意图不替代实际梯度实现。'),
    'lavis/configs/models/blip2/blip2_pretrain_opt2.7b.yaml': ('db5c5b', 'OPT2.7B预训练权重与空prompt配置，未下载权重。'),
    'lavis/configs/models/blip2/blip2_pretrain_flant5xl.yaml': ('db5c5b', 'FlanT5XL预训练224与空prompt，不能当caption微调配置。'),
    'lavis/configs/models/blip2/blip2_caption_flant5xl.yaml': ('db5c5b', 'caption配置364/FP32/freeze_vit False，说明阶段冻结范围变化。'),
    'lavis/projects/blip2/train/pretrain.yaml': ('db5c5b', '只有COCO/VG和10epoch等示例值，不是论文129M/250k完整训练方案。'),
    'lavis/projects/blip2/train/caption_coco_ft.yaml': ('db5c5b', 'OPT caption训练5epochs/364，含作者数据路径，未执行；本地batch不同于论文全局batch。'),
    'lavis/models/base_model.py': ('9c1315', '基类未补视觉冻结；两种gather的梯度路径不同，已有mixins不能冒认被BLIP2继承。'),
}
PARTIAL = {
    'lavis/models/blip2_models/Qformer.py': ([[1, 277], [378, 591], [677, 1130]], ['68335b', '185db1', 'eac347'],
        '945/1216行；共享SA、query/text独立FFN、仅query跨注意力、缓存和Q/T因果掩码、next-token shift与label smoothing。'),
    'lavis/models/eva_vit.py': ([[1, 19], [183, 442]], ['9c1315', 'a45f8c'],
        '279/442行；patch尺寸检查、保留CLS、1408宽39层输出，位置插值/权重加载没有替包装补requires_grad冻结。'),
}


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def check(item):
    path = ROOT / item['path']
    assert identity(path) == item, item['path']
    return path


def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def save(path, payload):
    with (ROOT / path).open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(payload, ensure_ascii=False, indent=2) + '\n')


def main():
    outputs = ['research/reading/multimodal-blip2-paper-v1-ledger.json',
               'research/reading/multimodal-blip2-code-v1-ledger.json',
               'research/multimodal-blip2-source-acceptance-v1.json']
    assert not any((ROOT / p).exists() for p in outputs), 'preserve existing records'
    manifests = [f'research/manifests/multimodal-blip2-{name}-v1.json'
                 for name in ['primary', 'code-intake', 'code', 'support', 'code-history']]
    paper, intake, code, support, history = map(load, manifests)
    assert paper['page_count'] == 13 and set(PAGES) == set(range(1, 14))
    check(paper['pdf'])
    texts = {row['page']: row['identity'] for row in paper['texts']}
    images = {row['page']: row['identity'] for row in paper['images']}
    assert set(texts) == set(images) == set(PAGES)
    page_rows = []
    for number, observation in PAGES.items():
        check(texts[number]); check(images[number])
        chunk = next(chunk for start, end, chunk in TEXT_READS if start <= number <= end)
        page_rows.append(dict(page=number, text=texts[number], image=images[number],
                              status='text_and_page_image_read', text_tool=chunk,
                              image_tool='view_image local150dpi actual page viewed', observation=observation))
    save(outputs[0], dict(status='all13pages_text_and_images_read', date='2026-10-13',
                          paper=paper['pdf'], manifest=identity(ROOT / manifests[0]), pages=page_rows,
                          figures_read=list(range(1, 8)), tables_read=list(range(1, 10)),
                          reference_pages_read=[9, 10, 11], cited_works_full_read_inferred=False,
                          unique_datawhale_full_reads_added=0, tokenizer_or_model_executed=False))
    rows = []
    assert code['commit'] == support['commit'] == intake['commit'] == '5ee63d688ba4cebff63acee04adaef2dee9af207'
    records = code['files'] + support['files']
    assert set(CODE) | set(PARTIAL) == {r['upstream_path'] for r in records}
    for record in records:
        path = check(record['identity'])
        raw = path.read_bytes()
        assert hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() == record['git_blob_sha1']
        line_count = len(raw.decode('utf-8').splitlines())
        assert line_count == record['line_count']
        name = record['upstream_path']
        if name in CODE:
            chunk, observation = CODE[name]
            ranges, chunks = [[1, line_count]], [chunk]
        else:
            ranges, chunks, observation = PARTIAL[name]
        assert all(1 <= start <= end <= line_count for start, end in ranges)
        read_lines = sum(end - start + 1 for start, end in ranges)
        rows.append(dict(commit=code['commit'], url=record['url'], identity=record['identity'],
                         line_count=line_count, ranges_read=ranges, read_line_count=read_lines, tools=chunks,
                         status='full_file_read' if read_lines == line_count else 'selected_ranges_read',
                         observation=observation))
    assert sum(r['status'] == 'full_file_read' for r in rows) == 14
    assert sum(r['status'] == 'selected_ranges_read' for r in rows) == 2
    patches = []
    for record in intake['records'] + history['records']:
        check(record['identity'])
    for item in history['selected_file_patches']:
        meta = json.loads(check(item['source']).read_text(encoding='utf-8'))
        source_patch = next(f['patch'] for f in meta['files'] if f['filename'] == item['upstream_path']).encode('utf-8')
        assert len(source_patch) == item['patch_utf8_bytes']
        assert hashlib.sha256(source_patch).hexdigest() == item['patch_sha256']
        length_fix = item['commit'].startswith('6491de0f')
        patches.append(dict(**item, status='selected_file_patch_read_not_full_revision',
                            tool='ec5ec5' if length_fix else '3192eb',
                            observation='阶段一max_text_length改成max_txt_len；不能推广到其他文件。' if length_fix
                            else '加入视觉参数requires_grad False；阶段一同时改样本键；T5新增零样本问答/lemma仍不让问题进入Q-Former。'))
    assert len(patches) == 4
    save(outputs[1], dict(status='14full_files_2partial_files_4later_file_patches_read', date='2026-10-13',
                          files=rows, later_revision_patches=patches,
                          version_boundary='early public source and separately identified fixes; no exact paper training provenance',
                          upstream_code_executed=False, dependency_installed=False, tokenizer_executed=False,
                          model_weights_downloaded=False, unique_datawhale_full_reads_added=0))
    scripts = [f'research/acquire-blip2-{name}-v1.py' for name in ['primary', 'code-intake', 'code', 'support', 'code-history']]
    scripts += ['research/record-blip2-reading-v1.py']
    for path in scripts:
        ast.parse((ROOT / path).read_text(encoding='utf-8'), filename=path)
    notes = ['research/reading/multimodal-blip2-paper-v1.md', 'research/reading/multimodal-blip2-code-v1.md']
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                  status='author_primary_reading_accepted_not_runtime_or_chapter_acceptance',
                  paper_pages_text_and_images=13, paper_asset_identities_verified=27,
                  selected_source_files_verified=16, history_and_intake_metadata_identities_verified=5,
                  full_source_files_read=14, partial_source_files_read=2, later_file_patches_read=4,
                  source_lines_actually_read=sum(r['read_line_count'] for r in rows),
                  acquisition_and_record_scripts_syntax_checked=6,
                  manifests=[identity(ROOT / p) for p in manifests], reading_ledgers=[identity(ROOT / p) for p in outputs[:2]],
                  notes=[identity(ROOT / p) for p in notes], scripts=[identity(ROOT / p) for p in scripts],
                  adopted=['query parameters distinct from question text', 'three distinct Q/T visibility patterns',
                           'EVA CLS retained; learned query aggregation then projection',
                           'OPT prefix and T5 encoder/decoder labels are different interfaces',
                           'early stage2 removes Qformer text modules',
                           'eval is not freezing; explicit later official requires_grad correction observed',
                           'caption/VQA fine tuning can update vision encoder; stage must be named'],
                  pending=['Flamingo adopted primary sources', 'full Lab100 input and experiment contract',
                           'fixed runnable model revision/checkpoint/processor/tokenizer contracts',
                           'T5 prefix/suffix dataset construction and selected-version training fields',
                           'Figure7 supervised question-conditioned VQA implementation/config conflict',
                           'numeric or runtime validation; 1604 prose/integration/browser/independent review'],
                  models_executed=0, upstream_code_executed=False, cloud_gpu_or_api_used=False,
                  unique_datawhale_full_reads_added=0, whole_goal='active full scope; private backup only')
    assert result['source_lines_actually_read'] == 3009
    save(outputs[2], result)
    print(json.dumps(dict(acceptance=identity(ROOT / outputs[2]), pages=13, verified_source_files=16,
                         full_files=14, partial_files=2, later_patches=4, actual_read_lines=3009,
                         models_executed=0), ensure_ascii=False))


if __name__ == '__main__':
    main()
