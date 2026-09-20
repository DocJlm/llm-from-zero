"""Record actual root readings summarized in gemma4-primary.md; acquisition stays separate."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
records = []


def add(entry, observation, status='full_text_read', **extra):
    cache = ROOT / entry['cache']
    assert hashlib.sha256(cache.read_bytes()).hexdigest() == entry['sha256'], cache
    records.append({'source': entry['url'], 'cache': entry['cache'], 'sha256': entry['sha256'],
                    'status': status, 'reader': 'root', 'date': '2026-09-20',
                    'observation': observation, 'notes': 'research/reading/gemma4-primary.md', **extra})


primary = json.loads((ROOT / 'research/manifests/gemma4-primary.json').read_text())['files']
add(primary[0], '17页全部文字含附录、参考条目与贡献名单；区分PLE有效/总参数、K=V原投影与最终缓存、视觉预算和音频评测集合；逐页笔记保存。未将参考目录当被引论文通读。',
    pages_read=list(range(1, 18)), page_images_viewed=[2, 3, 4, 5, 6, 7, 8, 16, 17],
    non_tutorial_pages=[10, 11, 12, 13, 14, 15])
add(primary[1], '仅核对arXiv版本元数据v2与日期；没有把整站导航HTML算教程。', status='metadata_checked')
add(primary[2], '已保存article正文19165字符全部阅读；5尺寸与输入模态/输出文本，音频CoVoST数值不同于报告，未合并；140预训练语言不等于同质能力。', extracted_characters=19165)
add(primary[3], '已保存article正文2126字符全部阅读；四型号3月31、MTP4月16、12B6月3，报告上传日期不当模型首发日期。', extracted_characters=2126)

jax = json.loads((ROOT / 'research/manifests/google-deepmind--gemma.json').read_text())
observations = {
'gemma/gm/nn/gemma4/_gemma4.py': 'E2B末20层共享KV且FFN加倍；E4B末18层共享不加倍；26B共享分支2112为路由704的3倍，固定入口无12B类。',
'gemma/gm/nn/gemma4/_config.py': 'sharing取最后独立同类型层；E2源14/13，E4源23/22；init_cache显式逐层完整K/V，不能直接许诺压缩缓存。',
'gemma/gm/nn/gemma4/_modules.py': 'PLE静态查表和当前输入投影组合后逐层门控残差；K/V同投影但norm/RoPE不同；滑动辅助mask本身双向。',
'gemma/gm/nn/gemma4/_layers.py': 'RMSNorm epsilon与学习scale；ClippedEinsum默认无限界不等于已量化或有限裁剪；兼容w_scale/shared scope。',
'gemma/gm/nn/gemma4/_moe.py': 'router归一化与专家输出scale、所选权重重归一化；dense演示计算所有专家，Block用Ragged路由计算。',
'gemma/gm/nn/gemma4/_transformer.py': '共享取当前new_cache对应源层，全局因果局部可视觉双向；末logit softcap30，return_last_only仅少词表投影。',
'gemma/gm/math/_positional_embeddings.py': 'pRoPE旋转每半部前1/4坐标，频率分母为完整head_dim；未旋转坐标保持，AST NumPy验证。',
'gemma/gm/nn/gemma4/vision/_preprocessing.py': 'resize floor后补极细图0尺寸边界；论文572×1024得96×192，1×10000得48×480。',
'gemma/gm/nn/gemma4/vision/_images.py': '行优先patch坐标、分解xy位置相加；padding -1归零，其余越界NaN；JAX/PIL路径不宣称像素完全相同。',
}
for path, observation in observations.items():
    row = next(x for x in jax['files'] if x['path'] == path)
    add({'cache': '.references/google-deepmind/gemma/' + path, 'sha256': row['sha256'],
         'url': f"https://github.com/google-deepmind/gemma/blob/{jax['commit']}/{path}"}, observation)

configs = json.loads((ROOT / 'research/manifests/gemma4-configs.json').read_text())['files']
seen = {}
size_observations = {
'E2B': '1536宽35层、28局部7全局；PLE256、共享末20层；局部/全局head_dim256/512，KV1/1。',
'E4B': '2560宽42层、35局部7全局；PLE256、共享末18层；局部/全局head_dim256/512，KV2/2。',
'12B': '3840宽48层、40局部8全局；KV8/1无PLE共享；直接6912像素patch和640波形接口。',
'26B-A4B': '2816宽30层、25局部5全局；KV8/2，128专家选8，路由宽704/共享2112；无PLE共享。',
'31B': '5376宽60层、50局部10全局；KV16/4无PLE共享；不把q_heads×head_dim当hidden_size。',
}
for row in configs:
    name = Path(row['cache']).name
    size = row['repository'].removeprefix('google/gemma-4-').removesuffix('-it')
    if name == 'config.json':
        obs = size_observations[size] + '词表262144且绑定输出；默认类不替代发布配置。'
    elif name == 'generation_config.json':
        obs = '采样温度1/top_p.95/top_k64；停止ID1/106/50，50名称未核查；' + ('另禁止258883/258882结束模态token。' if size == '12B' else '推荐配置不等于全部报告实验采样条件。')
    else:
        obs = '先全文E2B再全文差分12B；assistant映射model、历史thought清理条件、当前tool reasoning、arguments必须mapping；非小模型disabled thinking加空thought前缀。'
    prior = seen.get(row['sha256'])
    add(row, obs, status='duplicate_of_read' if prior else 'full_text_read',
        **({'duplicate_of': prior} if prior else {}))
    seen.setdefault(row['sha256'], row['url'])

unified_obs = {
'configuration_gemma4_unified.py': '类默认2304/30不可充当12B3840/48；global per-layer overrides、图像48patch/1120二维位置、audio640原始样点；末层全局。',
'modeling_gemma4_unified.py': '完整1402行；视觉LN→Dense→LN→pos→LN→RMS→Linear，35.176704M前部另14.7456M投影，整视觉49.922304M；文本scaling1、局部视觉双向、padding剔除与占位符数量核对。',
'processing_gemma4_unified.py': '音频数来自mask.sum及ceil原样点/640，SSCP注释不当实现；计数不自动重采样或按audio_seq_length截断；图像真实budget/视频时间戳。',
'image_processing_gemma4_unified.py': '16px小patch按空间3×3拼接原RGB成48px，非平均池化；合并后补齐坐标-1；预算70至1120与0边保护。',
'feature_extraction_gemma4_unified.py': '一维原波形分640，最后不满补零仍有效，批次padding另mask；641样点2帧、16kHz30秒750帧；无mel或Conformer。',
}
for row in json.loads((ROOT / 'research/manifests/gemma4-unified.json').read_text())['files']:
    add(row, unified_obs[Path(row['cache']).name])

destination = ROOT / 'research/reading/gemma4-source-records.jsonl'
destination.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records), encoding='utf-8')
inbox_path = ROOT / 'research/model-source-inbox.json'
inbox = json.loads(inbox_path.read_text(encoding='utf-8'))
google = next(x for x in inbox['families'] if x['family'] == 'Google/DeepMind')
google.update(state='gemma4_report_and_selected_implementations_read_family_incomplete',
              reading_records=['reading/gemma4-primary.md', 'reading/gemma4-source-records.jsonl'],
              next='Gemma4 v2报告17页、模型卡/发布页、选定9 JAX+15 HF配置模板+5 Unified源码按台账完成；历史Gemma1/2/3/3n与Gemini仍需全文调查，未完成家族专题。',
              repository_acquisition_state='pinned_snapshot_acquired_selected_files_read')
inbox_path.write_text(json.dumps(inbox, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'{len(records)} reading records with source SHA verified; duplicate bodies mapped explicitly.')
