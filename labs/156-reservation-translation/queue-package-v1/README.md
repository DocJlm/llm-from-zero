# 可恢复输入专用队列包

包含一个仅训练12步的原创SFT模型和16条诊断输入，无真值/生成器/训练器/评分器。联合率0/16，不是可用翻译系统。使用已有PyTorch CPU环境。python -B -X utf8 audit_entry.py --model model.pt --inputs inputs.jsonl --out queue --batch-size 4 --max-batches 1；去掉max-batches后续跑。完成后再运行不会加载模型或新增推理。
