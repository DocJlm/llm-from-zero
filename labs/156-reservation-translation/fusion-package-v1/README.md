# 四候选与融合输入专用包

四个提供者和融合模型均为原创12步诊断，联合率0/16。包中只有模型、16条输入、候选/推理代码，没有真值、生成器、训练器或语义评分器。先运行audit_entry.py candidate_cli.py generate，再运行audit_entry.py fusion_infer_cli.py；参数见工具help。候选生成与融合成本分别记录，不把复用当新生成。需要已有PyTorch CPU环境。
