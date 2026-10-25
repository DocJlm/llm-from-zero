# 原创小模型输入专用包

四个模型均仅训练12步，验证联合率均为0；蒸馏教师未达90%前提。输入为诊断测试8条和新条件OOD8条，非完整测试集。不含真值、渲染器、训练器或语义评分器。使用已有PyTorch 2.9.1 CPU；示例：python -B -X utf8 audit_entry.py --model sft.pt --inputs inputs.jsonl --out results。训练来源校验值仅为元数据。
