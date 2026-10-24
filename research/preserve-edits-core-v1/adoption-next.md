# Lab151核心之后直接接完整CPU流程

本批将实验方向落实为labs/151-preserve-edits/training-design.md和plan-v1.json。已实现原创建图、协议、155744参数三层模型、flow目标、前缀缓存和独立像素评分；源码研究不再作为下一步训练器实施的阻塞。正式仍337+7，三篇图像候选在hunyuan-image-code-v1/candidates。

下一直接接train.py、generate.py、evaluate.py与verify-workflow.py。训练按plan的text/clean/noisy三组，实际主线先6步/global4/两个微批；6与2+4比较完整model/Adam/scheduler/游标/RNG/验证选点payload。全局像素权重分母先求全batch，不能平均两微批局部均值。三组相同初始化和独立随机流，不用测试选点。完整3000更新×三种子仍按设计；短程失败也保存。

生成使用当前小模型真实预测与Euler，先8步，再验证full与clean/text前缀缓存；noisy组强制逐步重算条件。0/1/7及跨请求暂停保存x、下步索引、网格、请求游标/结果、图像/模型/协议/数据/源hash与RNG；重建缓存检查一致。核心cache含进程owner及参数版本，不能原样跨进程当持久化状态；恢复需由模型/请求身份重建并与保存tensor比较。训练检查点只在完整optimizer边界保存。

评分器已区分编辑/保持/对象/标签/额外墨迹。新增evaluate CLI必须处理请求清单、缺失、重复、坏PNG、尺寸和非有限原始生成标志，不得从重复结果挑好图。score.py的数组评分检查未覆盖文件协议，下一阶段补上。clean初步差或所有strict为0也如实留证，不能将oracle/copy/white对照当模型成绩。链式模式分开正确中间图条件与真实模型输出条件，后者必须读上一步输出。

实际读审计按角色/当前请求限制private真值和其他源图；加入三个越界探针。先保存旧实验文件指纹；新增.pt检查点放忽略路径，必要时只追加精确Lab151 ignore规则，禁止提交权重/优化器状态。完整短流程仓库外解包运行，比较所有非时间产物与来源，保留失败源/日志。

之后做模型专题、DiT带读、Image3带读、Lab151四正式页与两交互：VAE原生通道/帧重排/主干payload分开算，论文训练多Gen洞/当前生成full blocks/原创建模mask分开显示。全文搜索、导航、公式、答案、下载、移动/大字、进度书签均需实际本地验收。

保留全部其他家族、多模态、17方向、Datawhale真实阅读及整书验收公开。旧独立审阅与试听授权不扩用，0默认云费。私有持续commit/push，不以本批核心完成或包外成功标Goal complete。
