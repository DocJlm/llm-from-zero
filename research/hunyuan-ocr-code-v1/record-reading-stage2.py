from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-ocr-code-v1'
items=[
('ocr/tools/pipeline_count_and_pack.py',[[1,415]],'full_text_read','实际计数会打开图片跑processor，并非指南所说仅文本；缺图退化为带image模板的纯文本计数，异常0后过滤。缓存仅按源stem文件存在跳过，不核数据/模型/像素配置；ThreadPool unordered使固定shuffle seed不能保证原顺序相同。'),
('ocr/train/modeling_hunyuan_vl.py',[[434,587],[634,709]],'partial_text_read','新增读旧版RoPE频率与XD拼接和QK调用片段。旧版列表重复section*2，而原生固定版每项乘2；不同空间轴的CPU对照已证明不等价，未读完整旧文件、不认证其全部加载路径。'),
('ocr/train/dflash_utils.py',[[1,120]],'full_text_read','hidden_states选layer_id+1，避免把embedding层当第0decoder输出；sample支持argmax/完整softmax多项式。build_target_layer_ids(24,4)按end21产生不同于配置末22的列表，当前模型直接用配置，不当该helper实际采用。末尾外部数据集加载仅阅读，未下载或运行。'),
('ocr/train/dflash_draft.py',[[1,1025]],'full_text_read','补齐全文；MYDraft拷贝目标末层并冻结目标，anchor真实token/其余mask，同位置标签不移位，块内互见和严格锚点前context；有效权重再乘指数衰减，accuracy不衰减。forward将attention_mask当cu_seqlens且只传Flex block mask，dense备用mask未使用。推理helper为单请求、draft argmax与target采样匹配，默认EOS取draft config，完整接受/缓存尚未实跑。'),
('hf/dflash/dflash.py',[[1,188]],'full_text_read','发布草稿有fc拼多层目标状态、hidden RMS、五decoder层与末norm，无自身embedding/lm_head；它依靠外部目标/引擎，不能单独生成。HF此版无训练源码新增的Q/K对齐V dtype片段；未运行模型权重或服务。'),
('ocr/train/train_draft.py',[[1,267]],'full_text_read','真实入口打补丁后用MYDraft，dataset未传model_config却用要求position_ids的当前Packed collator；后续4D mask和cu_seqlens合同不同。Trainer接收loss字典但忽略num_items_in_batch，本批未运行多卡等有效token归约。'),
('ocr/train/dflash_draft_resume.py',[[1,199]],'full_text_read','继续训练仅换初始化路径，复用forward；未给checkpoint会随机初始化，但正常scratch入口拷末层。strict=False仅打印缺失/意外键，文件缺失会报错；不是严格拒绝所有不匹配。'),
('ocr/scripts/sft_dflash.sh',[[1,127]],'full_text_read','shell明确K8与block16，全局batch含world size/accum且一包多样本不可直接当原始样本数；末尾整段args被双引号作为一个参数传递，是命令采用前的边界，未执行shell或GPU训练。')]
p=R/'research/reading/hunyuan-ocr-code-files-v1.jsonl'
with p.open('a',encoding='utf8',newline='\n') as f:
    for name,ranges,status,note in items:
        src=C/name;n=len(src.read_text(encoding='utf8').splitlines());assert all(1<=a<=b<=n for a,b in ranges)
        f.write(json.dumps({'path':src.relative_to(R).as_posix(),'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'line_count':n,'read_ranges':ranges,'status':status,'observation':note,'scope':'Specific actual source reading; observations do not assert full framework compatibility or model quality','paper_credit':0,'Datawhale_credit':0},ensure_ascii=False)+'\n')
rows=[json.loads(s) for s in p.read_text(encoding='utf8').splitlines()];latest={x['path']:x for x in rows}
print({'events':len(rows),'unique_files':len(latest),'full':sum(x['status'].startswith('full_') for x in latest.values()),'partial':sum(x['status'].startswith('partial_') for x in latest.values())})
