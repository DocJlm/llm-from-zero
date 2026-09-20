"""Record explicitly completed reading ranges, not automatic reading inference."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[2]
READING=ROOT/'research/reading'
rows=[]

def add(repository,version,path,status,scope,points,caveats,url):
    p=ROOT/path
    rows.append(dict(repository=repository,commit=version,path=path,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
        status=status,read_date='2026-09-20',read_scope=scope,knowledge_points=points,
        writing_observations='从小数和形状进入；原论文方法与Gemma3n采用方式分开；引用不能替代推导。',
        technical_caveats=caveats,course_mapping='Gemma3n模型专题/官方资料与机制带读/Lab38',url=url))

add('arxiv','2310.07707v2','.references/google-primary/gemma3n-topic/matformer-2310.07707v2/source.pdf','full_text_read',
    '物理1–30页全部文字、附录A–G、参考文献/checklist；PNG2,3,4,6,7,8,9,15,17,18,20,21,22,23,24,25,26,27,28覆盖全部图1–11/表1–14',
    '前缀FFN、每步抽一个粒度、家族4X预算、梯度覆盖概率、Mix-n-Match启发式、检索encoder对齐条件',
    '有图表标记/计数不一致见逐页笔记；私有语言数据；非Gemma3n训练配方；未读全库源码','https://arxiv.org/pdf/2310.07707v2')
add('arxiv','2301.13310v2','.references/google-primary/gemma3n-topic/altup-2301.13310v2/source.pdf','full_text_read',
    '物理1–19页全部文字、补充A–G、参考文献；PNG2,5,6,7,8,9,15,16,17,18,19覆盖全部图1–6/表1–8/算法1–2',
    '原始固定标量预测校正、主干吃旧active、Recycled与Sequence扩展、87%速度分母及T5条件',
    'Table1正文与表不符、Table2列标签疑点；不计全T5X源码通读；Gemma3n作了输入相关改动','https://arxiv.org/pdf/2301.13310v2')
add('arxiv','2411.07501v4','.references/google-primary/gemma3n-topic/laurel-2411.07501v4/source.pdf','full_text_read',
    '物理1–11页全部文字与参考文献；本版本无独立附录；PNG2–9覆盖图1–3/表1–7和关键公式',
    'RW/LR/PA、共享或独立低秩矩阵、初始化梯度、2Dr直接计算、40/41层参数时延对照',
    'AB/BA次序与百分比有印刷疑点；匿名LLM不等于Gemma3n；Table4松上界不等同实际算术','https://arxiv.org/pdf/2411.07501v4')
prefix='.references/google-primary/gemma3n/'
for file,url,points in [
    ('overview.txt','https://ai.google.dev/gemma/docs/gemma-3n','有效参数与卸载，PLE大表并未消失，32K与模态入口'),
    ('developer-guide.txt','https://developers.googleblog.com/en/introducing-gemma-3n-developer-guide/','E2/E4共同优化、切片、动态执行发布时未实现、USM/MobileNet路线与限定设备速度'),
    ('model-card.txt','https://ai.google.dev/gemma/docs/gemma-3n/model_card','11T/140语言、PTIT分列/float32、32K总预算、GPQA非单调、训练recipe不足')]:
    add('Google official','2026-09-20 snapshot',prefix+file,'full_text_read','缓存提取正文全部，非全站外链',points,'网页快照不是固定版本训练报告；外链不计已读',url)
add('huggingface/transformers','c587bc884db2c2e31fc2b8102314656b17aa07b1',prefix+'huggingface/transformers/modeling_gemma3n.py','partial',
    '实际读131–150、890–1347、1602–1814；含完整RMSNorm/Laurel/MLP/AltUp/Attention/DecoderLayer/TextModel；其余模型与音频底层未通读',
    'PLE入口/上下文区分、corrected[1:]、router RMS/D、predict identity、activated系数、shared forward KV、scale1',
    '本轮只读未import运行上游；Float32norm与实验float64不同；不称全模型复现',
    'https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py')
add('huggingface/transformers','c587bc884db2c2e31fc2b8102314656b17aa07b1',prefix+'huggingface/transformers/configuration_gemma3n.py','partial',
    '1–206，完整TextConfig，其余音频/vision/combined config本轮未重读','E4默认35/15共享、4:1局部/全局、head256、D2048、GELU、rank64、局部512',
    '默认源码不替代未取得的受限checkpoint config',
    'https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/configuration_gemma3n.py')
add('google/gemma3n-slicing-configs','cf93a642430e7e6891ca38537b5c8d8dd9ba5a7e',prefix+'slicing/README.md','full_text_read',
    'README全部文字；链接图仅对应本轮已看developer-guide-3，不重复计读取其独立图片','PT MMLU配置与Mix-n-Match入口',
    'README有TODO链接，非完整复现配方','https://huggingface.co/google/gemma3n-slicing-configs/blob/cf93a642430e7e6891ca38537b5c8d8dd9ba5a7e/README.md')
add('google/gemma3n-slicing-configs','cf93a642430e7e6891ca38537b5c8d8dd9ba5a7e',prefix+'slicing/configs.csv','partial',
    '表头和前4数据行；官方E2及E4配置全字段；未重读余下行','E2跳20–24、FFN8192/16384、1.91/3.98有效口径',
    '不以PT结果代IT；其余配置采用root已有完整读取记录，作者本轮范围独立',
    'https://huggingface.co/google/gemma3n-slicing-configs/blob/cf93a642430e7e6891ca38537b5c8d8dd9ba5a7e/configs.csv')
for name,revision in [('gemma-3n-E2B-it','5e092ebca197cdcd8d8b195040accf22693501bc'),('gemma-3n-E4B-it','c1221e9c62e34a43ab7ffacd1be0ea71f126ef10')]:
    add('google/'+name,revision,prefix+'hf/'+name+'/api-model.json','partial','safetensors/config字段与完整chat_template_jinja逐项阅读，未读取所有API附带字段',
        'BF16计数、首system并首user、roles交替、assistant映射model、音图占位',
        'API元信息不是下载受限config/tokenizer或实际权重',f'https://huggingface.co/api/models/google/{name}/revision/{revision}')
for file,points in [('overview-0.png','2.55B标在PLE框，但与两张embedding合计一致；fast storage并不消失'),('developer-guide-2.jpg','七个五层block跳第五组，8x/4xFFN'),('developer-guide-3.png','MMLU5shot与effective横轴；Mix-n-Match点可高于E4；无误差条')]:
    add('Google official','2026-09-20 snapshot',prefix+'images/'+file,'full_text_read','实际打开并查看整图；状态含图像语义读取，不是可复制文字正文',points,
        '不按像素估计精确数据；不计其他未打开图片','https://developers.googleblog.com/en/introducing-gemma-3n-developer-guide/')

destination=READING/'gemma3n-topic-source-records.jsonl'
with destination.open('x',encoding='utf-8') as f:
    for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
sources={'scope':'Reading provenance only; paths in .references are private and not published','sources':rows}
with (ROOT/'labs/38-gemma3n/sources.json').open('x',encoding='utf-8') as f:
    json.dump(sources,f,ensure_ascii=False,indent=2);f.write('\n')
print(f'Recorded {len(rows)} explicitly read sources')
