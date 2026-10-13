"""Record completed manual reading and verify preserved source identities.

The observations below were authored after actual text/image/source reading.
This script checks files; it cannot infer or perform reading or model validation.
"""
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]

PAGES = {
    1: '指令跟随扩展到图片；85.1相对裁判分数与92.53集成成绩不能改成单模型通用准确率。',
    2: '相关工作区分端到端多模态模型与工具调用系统；文献引用不意味着已通读被引材料。',
    3: 'Table1文字描述和框送入纯文本教师；Table14引用在附录确实存在，图不是教师输入。',
    4: 'Figure1一层投影连接视觉网格和Vicuna；58K/23K/77K为指令数据条数，视觉序列不等于单个全局向量。',
    5: '阶段一冻视觉/语言、阶段二继续冻视觉；Table2绿色STOP也在非助手段边界，须核实现mask。',
    6: 'Table3定性输出长度不等于准确性；约80K唯一图与158K数据记录分开，GPT4案例不是本次统一API重跑。',
    7: 'Table4三类组成消融有数据量混杂；Table5三次推理与固定输出三次评审的方差分开。',
    8: 'Table6草莓与酸奶关系误配，但另一个口味未知；ScienceQA部分有图题可由文字答对。',
    9: 'Table7裁判集成92.53；Table8答案先行89.77位于last列，不能把相对before-last的1.15全归于次序。',
    10: '结论和参考起始；正式版本含后续Improved Baselines引用，不能冒充最早预印本。',
    11: '参考列表中基础模型、训练和评测文献只作为定位，条目阅读不增加被引全文计数。',
    12: '参考列表包含视觉、语言与应用工具；被引应用项目不自动进入1604课程范围。',
    13: '读完62条参考的末段；本批仍只接收这份25页论文，不冒称全部相关研究已核。',
    14: '附录A风险与过滤为作者历史声明；少量额外训练不包含基础塔预训练资源。',
    15: 'Table9鸡块地图回答解释玩笑也虚构底部文字；单例不能作为OCR全对证明。',
    16: 'Figure2网页代码中的段落ID由作者红字补上，未运行该代码且不是零修改功能成功。',
    17: 'Figure3食谱建议与湖景创作需分图片事实、常识和用户要求的虚构，不能一律同判。',
    18: 'Figure4电影结局和Figure5原作/改画定性问答不证明内部因果 grounding 或精确作者归属。',
    19: 'Figure6只记论文身份识别主张；Table10裁判最终选项正确但助手归属不一致。',
    20: '附录C Adam/无WD/FSDP/BF16/TF32为历史配置；Table11是11种简短描述措辞，匿名链接非当前验证。',
    21: 'Table12有16种详细描述措辞；CC3M短语频率筛选，Fig7前108182后31423唯一短语，非每图采样上限。',
    22: 'Table13纯文本few-shot构造要求可确定回答，但文字遗漏不等于图中不存在；另两类prompt不在本页完整给出。',
    23: 'Table14对应正文车辆行李案例，图片仅供论文读者参考，回答含位置事实与旅行常识推断。',
    24: 'Table15雪中消防栓few-shot扩展居民/交通风险，不能当成照片已经发生相关事故的证据。',
    25: 'Table16承认滑雪种类不确定又作可能性推断；说明确定性提示和示例并非完全一致，不擅自裁定真值。',
}
TEXT_READS = [(1, 4, 'c79d3e'), (5, 8, '873523'), (9, 12, '3e0978'),
              (13, 16, '3eca81'), (17, 20, '6e98be'), (21, 23, '5a7a30'), (24, 25, '92709c')]
CODE_OBSERVATIONS = {
    'README.md': ('801fbd', '全文279行；两个阶段命令选-2且有起止标记，固定依赖SHA；fastchat路径与树中llava不同，历史命令未执行。'),
    'LICENSE': ('0316c7', '全文201行Apache2.0；保留来源/修改/通知，不把代码许可推广成数据或模型许可。'),
    'pyproject.toml': ('801fbd', '全文30行；明确钉住作者Transformers分支，不能用当前pip版本替代原实现。'),
    'llava/conversation.py': ('0316c7', '全文263行；SINGLE/TWO模板分开，默认conv_v1_2；训练只取system/roles，不自动带入模板演示消息。'),
    'llava/train/train.py': ('e163fa', '全文502行；human段保留头两个位置，图像展开、冻结视觉、线性带bias、起止嵌入额外开启梯度；若干静态装载限制未运行。'),
    'llava/constants.py': ('801fbd', '全文4行；服务心跳/日志常量，不能从此文件推导视觉shape或训练参数。'),
    'scripts/extract_mm_projector.py': ('801fbd', '全文33行；也提取embed_tokens，不是只存投影，后续装载全键存在静态不兼容风险。'),
    'llava/eval/eval_gpt_review_visual.py': ('0316c7', '全文116行；裁判只收文字和框，按行zip配对，解析失败存-1且未见分数范围核验。'),
    'llava/eval/summarize_gpt_review.py': ('0316c7', '全文26行；分别均值并round3后取第二/第一乘100，非逐题比值均值，不过滤-1。'),
}
FORK_OBSERVATIONS = {
    'src/transformers/models/llama/modeling_llama.py': (
        [[1, 69], [443, 928]], ['941245', 'ddec91'],
        '限定555/1030行；视觉no_grad去CLS、投影在外、等长替换、因果/填充mask、旧嵌入每前向恢复、next-token shift和缓存输入。未读其他模型内部。'),
    'src/transformers/models/llama/configuration_llama.py': (
        [[1, 112]], ['b302b1'], '全文112行；默认类似7B，非13B配置；rms_norm_eps注释和默认不同，采用实际配置。'),
    'LICENSE': ([[1, 203]], ['b302b1'], '全文203行；Hugging Face版权和Apache2.0条款，保留来源而不提交快照。'),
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
    outputs = ['research/reading/multimodal-llava-paper-v1-ledger.json',
               'research/reading/multimodal-llava-code-v1-ledger.json',
               'research/multimodal-llava-source-acceptance-v1.json']
    assert not any((ROOT / p).exists() for p in outputs), 'preserve existing records'
    paper_path = 'research/manifests/multimodal-llava-primary-v1.json'
    intake_path = 'research/manifests/multimodal-llava-code-intake-v1.json'
    code_path = 'research/manifests/multimodal-llava-code-v1.json'
    fork_path = 'research/manifests/multimodal-llava-transformers-v1.json'
    paper, intake, code, fork = map(load, [paper_path, intake_path, code_path, fork_path])
    assert paper['page_count'] == 25 and set(PAGES) == set(range(1, 26))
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
    save(outputs[0], dict(status='all25pages_text_and_images_read', date='2026-10-13',
                          paper=paper['pdf'], manifest=identity(ROOT / paper_path), pages=page_rows,
                          figures_read=list(range(1, 8)), tables_read=list(range(1, 17)),
                          references_count=62, appendices_read=list('ABCDEF'),
                          cited_works_full_read_inferred=False, unique_datawhale_full_reads_added=0,
                          tokenizer_or_model_executed=False))
    rows = []
    assert code['commit'] == intake['commit'] == '4b29306ba46e9be8d281e6a7cfb668544a033ce8'
    assert fork['commit'] == '26356f0d07bacfb3857dafc7f8a519304b4c0572'
    assert set(CODE_OBSERVATIONS) == {r['upstream_path'] for r in code['files']}
    assert set(FORK_OBSERVATIONS) == {r['upstream_path'] for r in fork['files']}
    for group, manifest in [('llava', code), ('transformers_llava', fork)]:
        for record in manifest['files']:
            path = check(record['identity'])
            raw = path.read_bytes()
            assert hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() == record['git_blob_sha1']
            line_count = len(raw.decode('utf-8').splitlines())
            assert line_count == record['line_count']
            name = record['upstream_path']
            if group == 'llava':
                chunk, observation = CODE_OBSERVATIONS[name]
                ranges, chunks = [[1, line_count]], [chunk]
            else:
                ranges, chunks, observation = FORK_OBSERVATIONS[name]
            assert all(1 <= start <= end <= line_count for start, end in ranges)
            read_lines = sum(end - start + 1 for start, end in ranges)
            rows.append(dict(repository=group, commit=manifest['commit'], url=record['url'],
                             identity=record['identity'], line_count=line_count,
                             ranges_read=ranges, read_line_count=read_lines, tools=chunks,
                             status='full_file_read' if read_lines == line_count else 'selected_ranges_read',
                             observation=observation))
    for record in intake['records']:
        check(record['identity'])
    check(fork['tree_record']['identity']); check(fork['dependency'])
    assert sum(r['status'] == 'full_file_read' for r in rows) == 11
    assert sum(r['status'] == 'selected_ranges_read' for r in rows) == 1
    save(outputs[1], dict(status='11full_files_1partial_file_read', date='2026-10-13', files=rows,
                          version_boundary='early public release and exact declared dependency; not exact proceedings experiment provenance',
                          upstream_code_executed=False, dependency_installed=False,
                          tokenizer_executed=False, model_weights_downloaded=False,
                          unique_datawhale_full_reads_added=0))
    scripts = ['research/acquire-llava-primary-v1.py', 'research/acquire-llava-code-intake-v1.py',
               'research/acquire-llava-code-v1.py', 'research/acquire-llava-transformers-v1.py',
               'research/record-llava-reading-v1.py']
    for path in scripts:
        ast.parse((ROOT / path).read_text(encoding='utf-8'), filename=path)
    notes = ['research/reading/multimodal-llava-paper-v1.md', 'research/reading/multimodal-llava-code-v1.md']
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                  status='author_primary_source_reading_accepted_with_explicit_pending_items',
                  paper_pages_text_and_images=25, paper_asset_identities_verified=51,
                  selected_source_files_verified=12, code_tree_metadata_identities_verified=3,
                  full_source_files_read=11, partial_source_files_read=1,
                  source_lines_actually_read=sum(r['read_line_count'] for r in rows),
                  acquisition_and_record_scripts_syntax_checked=5,
                  manifests=[identity(ROOT / p) for p in [paper_path, intake_path, code_path, fork_path]],
                  reading_ledgers=[identity(ROOT / p) for p in outputs[:2]],
                  notes=[identity(ROOT / p) for p in notes],
                  scripts=[identity(ROOT / p) for p in scripts],
                  adopted=['two separate teacher-data and student-image paths',
                           'linear patch projection; selected early CLI uses layer-2 and strips CLS',
                           'vision no_grad separate from projector and frozen-decoder input gradient path',
                           'early implementation learns image boundary embeddings as well as projector',
                           'human span mask retains two prefix positions; no exact tokenizer alignment claimed',
                           'evaluation summary uses ratio of separately rounded mean scores'],
                  pending=['BLIP2 and Flamingo full adopted-source reading',
                           'original tokenizer exact mask positions and real checkpoint/processor identities',
                           'precise proceedings experiment commit and dataset sampling provenance',
                           'runtime verification of selected code paths and static concerns',
                           'Lab100 full input contract and CPU to multiGPU experimental design',
                           '1604 original prose, integration, browser QA and independent review'],
                  models_executed=0, upstream_code_executed=False, cloud_gpu_or_api_used=False,
                  unique_datawhale_full_reads_added=0, whole_goal='active full scope; private backup only')
    save(outputs[2], result)
    print(json.dumps(dict(acceptance=identity(ROOT / outputs[2]), pages=25,
                         verified_source_files=12, full_files=11, partial_files=1,
                         actual_read_lines=result['source_lines_actually_read'], models_executed=0), ensure_ascii=False))


if __name__ == '__main__':
    main()
