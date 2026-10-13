# 1604固定模型协议、全量输入准备和tiny接口验证

2026-10-13。前批460e67dc已私有push，本轮b4503b核工作树干净。这里接收Lab100的完整CPU至多GPU**实验设计及有限CPU执行**，不把设计表格冒称7B或GPU结果。原Lab100冻结78文件/参考答案未调整。

## 素材和版本

`0de34c`执行`build-connector-model-protocol-v1.py`：12张Lab99原创几何图逐字节复制，24单图问答，source_group按4/1/1个组合分train/validation/test，例数16/4/4；同图不同视图和问题改写不跨组。额外4条为双图正反顺序、无图、错误前提，单列诊断。不将同一个绘图程序产物称为现实泛化基准。

`real-model-spec.json`10492B，SHA `ee23a592e476582c5b63687ac7bc2ccef9d72e85c80c3e8f0576eea6f6a08a66`。13小文件沿用已核SHA，3权重仍只远端声明；没有下载权重。配置/定义算术得到语言6738939904、视觉303507456、连接器20979712，合计7063427072，二字节payload与index声明14126854144吻合；没有据此声称逐权重张量实核或实测显存。

## 真实输入处理

`76ec84`→句柄51332→`675a68`正常exit0，处理24训练格式+28推理格式，再乘两种几何，共104记录。使用固定本地LlamaTokenizerFast/CLIPImageProcessor/LlavaProcessor，无模型实例；单轮有界合同采用前批修订标签策略。保存每例prompt、完整ID/offset/答案范围、像素NPZ和两个整组batch，manifest逐文件身份。

`0c5818`实际输入长18–1177，训练每例5个有效目标（答案4+EOS1）。检查逐例图像身份与顺序、576倍位置、独立展开ID与processor真实ID、答案独立解码、外侧非空白排除和context预留；训练右pad/推理左pad，含混合0/1/2图batch。一次合全部样本的batch仅检查数组合同，不把它当7B建议batch。

`d98186`实际14项拒绝检查通过：保留图片token、角色文字、空答案、未知图、重复图、缺EOS策略、展开后超长、每行标记错配/缺像素、混合模式、空batch、混合几何，以及已有输出/越界输出两个CLIexit2。成功运行所有manifest文件再次核SHA保持原样。真实拒绝文本保存在`connector-real-input-boundaries-v1.json`，不制造模型错误。

## 真实HF代码的随机tiny模型

`35c298`→95963→`cf084a`正常exit0；`5d43de`读报告。固定Torch2.9.1+cpu、Transformers4.57.3，seed1604、单线程、FP32、eager。CLIP图16/patch4、视觉宽16/两层；Llama宽16/两层/4Q-KV头/词表64；16图像位置，image60/pad61是这个随机小配置的自定义ID，不能套到7B真实词表。总13360参数、projector544，全部随机初始化数组和输入已保存NPZ。

28项实际检查通过：CLIP选层去CLS、投影位置数、手工embedding替换与模型logits、手工一次shift CE、只开四张量、冻结LM的输入梯度、四参数有限非零grad、冻结参数无grad、非重入检查点、一次SGD仅四参数改变、no_grad真实反向错误、KV缓存与全重算、生成前缀/新token边界及视觉塔只执行一次。no_grad错误原文保留；随机生成54/53只是符号ID，不解读成答案。

独立拼接前向与CE最大差0；checkpoint四梯度差0；cache末logit最大差3.72529e-8。顺序模拟两rank的2对3目标：按全局分母后四梯度最大差1.19209e-7，直接平均本地均值最大差0.2041945。**没有创建进程组，没有真实DDP/NCCL/FSDP通信**；该比较只核缩放代数。projector输出grad范数0.603072，无no_grad包裹冻结LM。

报告5829B，SHA `6c07d47e01c91acca21a820cf083477a6a6168969e62c4078336d9c9ce84f24d`。本批是实际运行上游HF随机tiny模型，不再沿用“上游模型类完全未执行”的旧描述；预训练模型执行仍为0。

## 设计与文档阅读范围

`REAL_MODEL_PROTOCOL.md`包含固定素材/模型、两种几何、标签/EOS/padding、权重校验和离线加载、teacher forcing/free generation、20步适配及3种子/三个对照、validation选checkpoint、资源算术、单GPU测量矩阵、DDP全局目标分母、FSDP冻结包装与保存恢复及输出/失败标准。模型运行片段仅作语法检查，没有执行下载/7B推理/训练循环。多GPU是完整设计，真实分布式实现与运行需按协议另行验证；不由tiny单进程结果宣称通过。

PyTorch官方网页新核：stable/main已指更新版本，最终采用明确2.9。DDP的输入自行分配、梯度平均、包装顺序、非重入checkpoint/no_sync段已读（turn684view0/turn685view0）；FSDP冻结同质组、子模块forward/聚合、同步与clip段已读（turn685view1/2/3）。不标全文。`7eb2ad`保存两页HTML快照与SHA到忽略目录，manifest为`manifests/connector-distributed-docs-v1.json`。FSDP2仅打开定位，未采用或计全文，不把2.14 API混入2.9协议。

脚本与协议验收另见`connector-model-protocol-acceptance-v1.json`。本轮首次大批旧文件展示162573发生截断，仅用于参考定位，不计新原文阅读；实际用到的v2标签入口和素材结构55d436已定点查看。

后续仍需1604正式正文、推导/练习、原创交互和站点接入QA。网站228内容+7导航未改，未构建，没有预训练权重/训练质量/GPU/API结果，Datawhale唯一全文新增0。Goal保持完整active；私有备份不等于整章或整书验收。
