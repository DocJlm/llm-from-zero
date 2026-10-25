# 预约通知翻译：代码与数据包

本包包含原创训练数据、评分真值、源程序、已选短模型、量化包、当前完整预算计划和诊断报告。它是学习与评估包；独立PTQ推理包另行提供，不含真值、训练器或评分器。BOOK-LICENSE.txt是项目许可，package-manifest.json逐文件记录SHA256。

先运行标准库评分示例（所有命令从本目录执行，新输出目录须不存在）：

```powershell
python -B -X utf8 score_cli.py --inputs scorer-package-v2/inputs.jsonl --truth scorer-package-v2/truth.jsonl --responses scorer-package-v2/controls.jsonl --out scored-controls
```

预期联合6/8、缺失1条。它是人工对照，不能称模型准确率。

神经实验记录使用Python3.13.7、PyTorch2.9.1+cpu、NumPy2.3.5。可以使用已有兼容环境，或自行建立隔离环境；下面的安装会联网下载CPU依赖，不运行训练，也不购买云资源：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy==2.3.5
.\.venv\Scripts\python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
```

以下的`python`应指上述环境的解释器，或改为完整解释器路径。不同版本不承诺恢复逐位一致；重建环境也不等于原训练检查点已恢复。

```powershell
python -B -X utf8 backend_queue_cli.py --backend ptq-fusion --model ptq-v1/fusion/int4/selected.qpack --inputs runs/fusion-eval-v1/inputs.jsonl --candidates runs/fusion-eval-v1/neural-candidates.jsonl --out runs/new-reader-F --max-batches 1
python -B -X utf8 backend_queue_cli.py --backend ptq-fusion --model ptq-v1/fusion/int4/selected.qpack --inputs runs/fusion-eval-v1/inputs.jsonl --candidates runs/fusion-eval-v1/neural-candidates.jsonl --out runs/new-reader-F
python -B -X utf8 backend_report_cli.py score --inputs runs/fusion-eval-v1/inputs.jsonl --truth runs/ptq-evaluation-v1/truth.jsonl --responses runs/new-reader-F/responses.jsonl --queue runs/new-reader-F --out runs/new-reader-F/report.json
```

base、fusion、ptq-base、ptq-fusion入口都保留；F必须提供候选，基础模型不接受候选。当前只有12步短模型，评分均0/16；回读PTQ后仍FP32计算，没有原生低位加速。候选沿用FP32提供者。

训练恢复示例，先到5再到12，总预算一直为12：

```powershell
python -B -X utf8 train_cli.py --mode sft --data data-v2/diagnostic --vocabulary prepared-v2/diagnostic/vocabulary.json --out runs/new-sft --steps 12 --until 5
python -B -X utf8 train_cli.py --mode sft --data data-v2/diagnostic --vocabulary prepared-v2/diagnostic/vocabulary.json --out runs/new-sft --steps 12 --until 12 --resume
```

旧优化器检查点未打包；以上从新初始化重建，不承诺能续接原机器上的私有检查点。原已选model.pt足够推理。数据v2、prepared-v2和原始模型字节保持；脚本不要修改后又冒称同一签名续跑。

完整计划见plans/cpu-full-v1、plans/fusion-full-v2、plans/ptq-full-v1；先读JSON的prerequisites与scope，再用相应plan_cli.py、fusion_plan_cli.py、ptq_plan_cli.py查看。默认不执行，必须显式--execute；PTQ先要求完整模型与匹配候选，不能把12步模型当1000步完成。教师未达到验证90%门槛时，完整蒸馏拒绝；诊断例外最多12步。GPU/DDP运行时尚未实现，扩展设计在正式实验页。

原始产物内可能记录历史机器路径，这是来源追溯字段，不表示推理必须使用该路径。推理读取当前命令提供的文件，以字节摘要核验。结果中的时间、内存与失败状态为原诊断事实；没有补填三seed、完整训练或上游混元成绩。
