# 直接接续：OCR采用源码 → 原创实验与正文

本批已完成两篇报告全部77页文字及31页选定图表、15份完整文件/1份部分阅读；正式333+7保持。先用本批固定身份接续，不重新下载同版报告或把索引计成阅读。

1. 固定必要采用代码：OCR1ef4179e中的train/modeling_hunyuan_vl.py、data_processor/data_utils、tools/pipeline_count_and_pack/pack_utils/pack_from_counted；HF47644ecc的dflash/config与实际draft代码（后者尚未获取）。按实际依赖只扩必要processor/模型定义，记录精确版本；不安装全套GPU框架。核max_pixels与size优先级、2×2合并、XD-RoPE、padding与多图边界。
2. DFlash只核本书采用的训练与接受合同：train/dflash_draft、dflash_draft_resume、dflash_utils和配置/实际入口；B16与15候选、K16论文/K8指南、随机/末层初始化、[1,8,15,22]目标层、mask锚点与padding、损失有效分母。若讲随机分布保持，必须读采用引擎实际接受/残差与采样变换；否则明确只做greedy等价，不凭README宣称随机路径无损。
3. 奖励与推理后处理分别查inference/utils/tasks.py、output_utils.py、train_verl/reward/ocr_scorer.py、ocr_utils.py、task_scorers/spotting.py、parsing.py及必要text_metrics、train_grpo.sh。只对采用的数值机制做小CPU合同：空图、空字符串、贪心匹配次序、M0/多余表、尾部8次字符重复、IcePop通过mask分母/全过滤、score映射。不要把发布脚手架默认配置冒称原报告完整配方，也不扩到不采用的Ray/全裁判服务审计。
4. 形成候选正文：混元理解与OCR身份分开，1.0统一结构/多任务、1.5忠实转写/数据工程/并行草稿两篇带读。Vision有限公开信息可独立小节，未知结构保留未知；无须凭空补技术报告。整理准确互链与问题→例子→公式，不仅罗列榜单。
5. 原创Lab150方向见teaching-adoption.md：自造文档、成对字符扰动、2D位置与结构评分，先做真正读取像素的小模型；可扩并行块草稿。先定完整CPU→8GPU设计，再核心实现、恢复/评分/包外验证，最后正式页与交互。当前没有Lab150代码、完整设计、训练或成绩。
6. 其后继续混元关键图像/视频/声音多模态、其他既定家族、Datawhale逐文件真实阅读、整书验收与公开发布。HY2挑战页只在新线索或最终发布刷新，不每批重复请求。现有私有push授权持续有效。

待读范围由文件台账与cache索引决定：OCR旧英文README只有1–90行；中文重复版与HF主卡/旧卡/模板仍未读。新获取文件逐个记录，外链论文按实际采用再读。检查点51本地张量和旧来源保持；不要创建新代理或把旧听核/审阅授权扩到本批。
