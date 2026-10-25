# Lab154资产采用来源与实际范围

## glTF固定标准

缓存沿用`.references/hunyuan-3d-pbr-v1/external/gltf-2.0.html`；在线页复核版本2.0.1、commit8e798b02d254cea97659a333cfcb20875b62bdd4。新增实际文字/代码阅读：3.6.1.1/.2；3.6.2.1/.2/.4/.5；3.7.1、3.7.2.1；3.7.4中正/负行列式绕序的一个段落及说明。图示未打开，不加图片阅读信用。

具体观察：buffer本身无类型且采用小端；bufferView不可混装索引与属性；accessor类型/count/偏移/stride共同决定实际范围。float32不得含NaN/Inf，顶点属性4字节对齐，POSITION必须给与二进制一致的min/max。所有属性count一致，三角索引数量为3的倍数且小于顶点数，不能用类型最大值做普通索引。正行列式按逆时针正面，本实验不使用负尺度。UV拆点需在拓扑检查中恢复位置共用关系。

未读3.6.2.3稀疏accessor、morph/skin正文、所有schema全文；不因复制标准HTML或看到目录而补信用。初次两个小节id未命中，随后从实际标题取id重新读取，未把失败查找计已读。此前3.8、3.9.2和B.3记录复用，不重复信用。

## 官方格式校验器

在线GitHub页面与npm网页读取失败后，直接从npm官方注册表取得gltf-validator最新metadata，再固定2.0.0-dev.3.10 tarball。metadata指向KhronosGroup/glTF-Validator，package author为Khronos Group、license字段Apache-2.0；tarball字节与注册表SHA512 integrity一致。每个解包路径检查限定缓存内且拒绝符号链接。

README.md、package.json、index.js实际全文读。接口说明提示：不提供externalResourceFunction会漏掉外部资源验证，因此本批提供限定资产目录的本地读取回调，并记录读到的bin/图片hash。没有ignoredIssues、onlyIssues或severityOverrides；全部报告落盘，报告未截断。编译gltf_validator.dart.js仅执行未通读，LICENSE主体下载未读，不宣称审计整个工具实现。

13次实际验证：12个正常格式文件均0错误/0警告；一个人工设置byteOffset=1的负例得到4错误。标准材质未用的教学星标签纹理被提示UNUSED_OBJECT，完整保留。它经本实验extras引用供标签评分，读回器另外检查；格式合法并不能判定背面复制图案是否正确。

## 工程与视觉证据边界

初版28项、当前30项mechanics检查覆盖解析球/盒/环的闭合体积、绕序、独立求交/最近点、材质与单位回读、多图集以及坏索引/偏移/范围/因子/路径/内容拒绝。10项field文件检查覆盖完整旧场与9种损坏；这强化资产消费者，并未修改冻结的v1推理生产器。

五对控制资产使用固定解析对象，完整per-object评分来自实际glTF/bin/PNG回读，未读取导出前的预测数组。真值只在评分端传入。正对照通过、四负对照拒绝，不能推广为神经模型质量或任意数据上的评分充分性证明。

实际看过asset-controls-v1/control-renders.png（五方法各前/侧/后共15图）与asset-package-v2/outside/views.png（3相机×4灯共12图）。包外全部40组数组逐位对比，图像抽看12组；不把未看的其余28组写成逐幅视觉审阅。包外复用现有运行库，只阻止Python socket入口，不声称OS沙箱或任意外部软件一致性。本批0神经/梯度/优化/完整训练、0新论文全文/新Datawhale信用。

最终复查增加了normalTexture与texCoord=1的拒绝分支，避免限定读取器静默忽略未实现材质。旧源保存before-code，mechanics-v2新增两负例；12个有效资产都用当前读取器重新加载，两个格式夹具v1/v2所有字节相同。包外v2按当前代码重跑；未重复神经训练，也未把初版与当前检查数相加成独立项。
