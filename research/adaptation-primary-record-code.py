"""Serialize manually inspected scopes; this script does not decide what was read."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
SCOPE={
 'microsoft/LoRA': {
  'README.md': ('full', '替换选中层、训练bias与导出adapter、默认eval merge的配置条件', 'README范围不替代完整训练器和权重读取'),
  'LICENSE.md': ('license', 'MIT原许可', '源码许可不推出基础模型或论文许可'),
  'setup.py': ('full', 'loralib0.1.2与Python>=3.6元信息', '不是完整训练环境锁文件'),
  'loralib/__init__.py': ('full', '导出layers与utils', '未导入执行'),
  'loralib/layers.py': ('full', 'Linear/Embedding/MergedLinear/Conv因子布局和初始化、dropout、merge', '实际A/B初始化与部分注释不同；仅静态阅读'),
  'loralib/utils.py': ('full', '参数名筛选requires_grad与adapter-only状态导出', '保存选择bias必须与训练相配；不是完整续训'),
  'examples/NLG/src/model.py': ('full', 'GPT2 fused QV分组，fan-in-out及merge_weights=False，tied head、mask', '该例不自动merge；训练器/数据未读'),
 },
 'artidoro/qlora': {
  'README.md': ('full', 'NF4/DQ/compute_dtype配置与已知恢复限制', '历史repo行为不代表今天所有库'),
  'LICENSE': ('license', 'MIT原许可', '不覆盖LLaMA基座许可'),
  'requirements.txt': ('full', 'bnb0.40.0、PEFT0.4.0、transformers4.31.0固定依赖', '没有安装，Torch/CUDA未被完整固定'),
  'qlora.py': ('full', '全部数据、target扫描、dtype、collator、MMLU评估、训练和保存流程', '参数计数除2、初始化后设seed、adapter恢复非完整恢复均保留'),
  'scripts/finetune_guanaco_7b.sh': ('full', 'r64 alpha16 NF4 BF16 batch1×16 1875步lr2e-4 dropout.1', '--lora_modules字段实际上进入未使用extra_args'),
  'scripts/finetune_guanaco_65b.sh': ('full', 'lr1e-4 dropout.05，其余共享Guanaco条件', '脚本不是本书已跑65B实验'),
 },
 'huggingface/peft': {
  'src/peft/tuners/lora.py': ([[46,117],[183,318],[639,834],[1092,1146]], 'target后缀/regex、因子初始化、普通merge与4bit分支', '其余类与模型包装器未读，779–806截断处已重读'),
  'src/peft/utils/other.py': ([[62,108]], 'kbit准备冻结base/FP32转换、embedding输出梯度hook', '输出requires_grad不等于解冻embedding参数'),
  'LICENSE': ('license', 'Apache2原许可全文', '未将实现复制进教学程序'),
 },
 'bitsandbytes-foundation/bitsandbytes': {
  'bitsandbytes/functional.py': ([[169,188],[236,353],[570,924],[1454,1514]], 'NF4/动态8bit码本，ceil尾块，DQ偏移与恢复，paged API与gemv', '4bit量化CUDA限制；双量化非直接E4M3格式'),
  'bitsandbytes/nn/modules.py': ([[141,233]], '4bit封装、CUDA量化、输入计算dtype与输出cast', '未执行CUDA'),
  'bitsandbytes/autograd/_functions.py': ([[494,579]], 'dequant浮点matmul与grad_input、base无梯度', '单向量无梯度推理分支另算'),
  'bitsandbytes/optim/optimizer.py': ([[242,324],[373,445]], 'prefetch、numel阈值与双优化器状态', '未读全部optimizer更新kernel或测迁移速度'),
  'bitsandbytes/optim/adamw.py': ('full', 'paged/8bit/32bit选项相互独立', 'paged32bit并非量化优化器状态'),
  'csrc/kernels.cu': ([[223,337],[727,900]], 'NF4中点判断、索引解码、高低半字节及scale', '未审阅全部kernel，不宣称教学oracle与CUDA位级相同'),
  'LICENSE': ('license', 'MIT原许可全文', '不推出论文许可'),
 },
}
records=[]
for repo, files in SCOPE.items():
    manifest=json.loads((ROOT/f'research/manifests/adaptation-primary-{repo.replace("/","--")}.json').read_text(encoding='utf-8'))
    for entry in manifest['files']:
        scope,knowledge,caveat=files[entry['upstream_path']]
        records.append(dict(repository=repo,commit=manifest['commit'],path=entry['path'],
                            status='non_tutorial' if scope=='license' else ('full_text_read' if scope=='full' else 'partial'),
                            read_scope=('full file, including license metadata' if isinstance(scope,str) else {'inclusive_lines':scope}),
                            knowledge_points=[knowledge],writing_observations=['按本文件实际张量与调用路径解释，不把方法论文概括当库行为。'],
                            technical_caveats=[caveat],course_mapping=['第十编 LoRA/QLoRA'],
                            reader='/root/read_foundations',read_date='2026-09-20',sha256=entry['sha256']))
destination=ROOT/'research/reading/adaptation-primary-code-reading.jsonl'
with destination.open('x',encoding='utf-8',newline='\n') as f:
    for record in records:f.write(json.dumps(record,ensure_ascii=False)+'\n')
print(len(records),'file records; no inferred full-repository reading')
