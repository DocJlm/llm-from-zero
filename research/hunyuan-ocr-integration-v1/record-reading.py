from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
old='.references/hunyuan-ocr-code-v1/ocr/'
new='.references/hunyuan-ocr-integration-v1/'
items=[
(old+'inference/utils/tasks.py',[[1,77]],'full_text_read','12个推理任务提示不等于7个reward类别；doc_parse明确忽略页眉页脚，layout_parse覆盖全部布局，spotting JSON是0–1000两角点坐标。'),
(old+'inference/utils/output_utils.py',[[1,732]],'full_text_read','已分1–265和266–732读全文。尾部重复按字符，流式4000起每1000检查，最终2000字符起另用10次/至少2字符单元；10类doc_parse变换会改动原文。表格保护按行，表体无标签的坐标行可能被删；aligned续行与独立gather分开。CLI会递归删除输出目录，未执行；AST只取函数/纯常量，流客户端用透明替身。'),
(old+'train_verl/reward/ocr_scorer.py',[[1,309]],'full_text_read','TaskType英文子串分派有先后顺序，brief_translation同时符合IE和translation，IE先行。外层拒绝空response并回reward−1/decision−2；judge文本不是像素证据。Final Score: 50可按前导单数字读成5，VQA则检查0/1格式。无裁判API调用。'),
(old+'train_verl/reward/ocr_utils.py',[[1,110]],'full_text_read','归一化删标签/空白并转换部分下标；翻译映射0/2/4/5到0/.2/.8/1，helper自身不clamp；依靠外层格式验证并不保证正则不接受数值前缀。'),
(old+'train_verl/reward/task_scorers/spotting.py',[[1,339]],'full_text_read','首次输出截断后完整重读339行。四输出解析、JSON小数坐标转int、贪心IoU阈值.5；顺序可改变配对。全局去句点快捷比较令同框12.5与125相等；空列表快捷相等与格式识别unknown并存，低层多余空文本框可能不产生距离。不能把这些函数合成例当模型成绩。'),
(old+'train_verl/reward/task_scorers/parsing.py',[[1,303]],'full_text_read','文本/表格匹配与TEDS组合不等于论文1D探针与去样式方案。双换行占位字符2与strip("2")碰撞，22对空可得1；>.99文本分支会提前返回。表格需同数、按文本贪心匹配，组合.5文本+.25TEDS+.25结构TEDS并有阈值；重复惩罚有长度与次数条件。本批未执行TEDS后端。'),
(old+'train_verl/reward/task_scorers/text_metrics.py',[[1,50]],'full_text_read','编辑距离先C扩展后Python降级，归一化最长长度，空串条件单列。CPU诊断强制走纯Python实现，无安装。'),
(old+'train_verl/train_grpo.sh',[[1,332]],'full_text_read','默认train/mini128、lr1e-6、n16、KLloss.001、8k提示+8k响应，与报告512/4e-6分开。PPO low.2/high.28、dual c1.5，不是IS .2–5。仅阅读shell，未起训练、Ray或GPU。'),
(new+'ocr/train/trainer.py',[[1,123]],'full_text_read','旧replace_hunyuanocr_attention_class已移除而早前draft入口仍导入；辅助打印仍使用perceive/embed_tokens旧名称。是具体接口不一致，不扩大成全部框架不兼容结论，不为此全面修上游。'),
(new+'ocr/train_verl/reward_ocr.py',[[1,112]],'full_text_read','适配器原样传负reward至score，acc只判断reward>0；.4也acc1。文档说−1丢弃，但本适配器不足以证明下游实际样本删除；未运行完整trainer。'),
(new+'verl/verl/trainer/ppo/rollout_corr_helper.py',[[75,75],[93,129],[415,655]],'partial_text_read','读取SAFETY_BOUND、完整阈值解析、metrics尾部与完整compute_rollout_correction_weights；其余未读。双界越界置零IS并detach，原response_mask不改，.2–5不是PPO clip。诊断仅stub计算指标，不改权重算法。'),
(new+'verl/verl/trainer/ppo/core_algos.py',[[1138,1199],[1279,1369]],'partial_text_read','只读完整agg_loss与compute_policy_loss_vanilla两个函数。IS乘PG后用原response_mask聚合，默认token-mean仍计零权重token；与论文保留token分母不同。DP要显式global count，单进程代数检验不是DDP实跑；未追全部actor/KL调用链。'),
(new+'verl/verl/workers/config/actor.py',[[69,198]],'partial_text_read','选读PolicyLossConfig/ActorConfig及默认上下文：vanilla、token-mean、global_batch_info。未将配置默认等同完整启动后已验证的所有有效配置。')]
rows=[]
for name,ranges,status,note in items:
    p=R/name;n=len(p.read_text(encoding='utf8').splitlines())
    assert all(1<=a<=b<=n for a,b in ranges),(name,n)
    if status=='full_text_read':assert ranges==[[1,n]],(name,n)
    rows.append({'path':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'line_count':n,'read_ranges':ranges,'status':status,'observation':note,'paper_credit':0,'Datawhale_credit':0})
assert len(rows)==13 and sum(x['status']=='full_text_read' for x in rows)==10
with (R/'research/reading/hunyuan-ocr-integration-files-v1.jsonl').open('x',encoding='utf8',newline='\n') as f:
    for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
print({'full':10,'partial':3,'unread_new':['ocr/train_verl/ADAPTATION_en.md'],'metadata_only':['verl/head.json']})
