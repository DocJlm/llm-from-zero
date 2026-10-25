# 下一批：完整运行合同、逐视图对照与正式集成

父e10740c3，上一轮progress。Lab154本批完成实际网格/glTF、文件回读评分、解析正负对照、官方格式校验及包外资产重渲染。Goal active，完整实验和整书尚未完成，正式349内容+7导航保持。

## 可复用证据

- 新模块`labs/154-star-surface/star3d_assets/`：marching tetrahedra、三角图集、小端float32/uint32 glTF导出、限定格式加载、CPU BVH射线奇偶/最近点、回读材质与10相机×4新灯评分。原star3d源码、501项旧产物（README除外）、训练/推理记录保持；本批0神经前向/反传/更新。
- `asset_cli.py`提供control/export-field/score，`view_asset.py`只从文件渲染。五对解析L0/L1资产与两个格式夹具共12有效格式文件；当前30项网格/格式/BVH检查（初版28项另存），10项场文件合同检查通过。旧16³共享场仍无零面，真实failure.json保留，无假模型资产。
- 解析正对照9836焊接顶点/19672面，无边界/非流形/朝向冲突，体积IoU .993917、未见轮廓.994092、深度MAE .001385；正面星IoU1、背面星FP0。四负对照均被拒绝：复制背面星FP .042647，薄片体积IoU .029197，灰材质和烘焙明暗违反材质/换灯门。阈值未降低，覆盖率按各视角最低值加严已记录AMENDMENTS_02。
- 官方npm gltf-validator **2.0.0-dev.3.10**，仓库KhronosGroup/glTF-Validator；注册表SHA512校验匹配，缓存仅在.references，没有改package.json/node_modules。README、package.json和index.js全文读；编译Dart JS仅执行未通读，LICENSE主体未读。12文件0error/0warning，教学star纹理有UNUSED_OBJECT info（多图集3条），未屏蔽；故意accessor未对齐样例报4error。13次校验不等于质量得分。
- `results/asset-package-v2/asset-package.zip`包含解析正对照与最小查看器；在外部临时目录`C:/Users/___/AppData/Local/Temp/llm-zero-star154-assets-m88oo0xs`，没有truth/生成器/Torch导入，40组渲染数组与项目内逐位相同；文件hash不变。当前和前一包外临时目录仍保留，无进程。已有core的旧临时目录也未动。
- 已实际看过控制样例15幅拼图和包外12幅相机/新灯拼图。全部是解析对照，不是神经生成图片；没有站点构建、浏览器或第三方渲染器画质等价性宣称。

## 直接继续

1. 补逐视图C推理产物和共同像素指标，不能让不输出统一资产的方法伪领网格分数。增加跨物体汇总与Wilson区间、多seed原始/汇总表；缺失资产/no_surface必须计入分母，不能删坏例。
2. 接通完整CPU配置的验证集资产评分/检查点选择与恢复；GPU/DDP按既定全局批量/预算给可执行配置和明确验证范围。不要默认跑5000/20000步或租云GPU，不要求短诊断训练学成形状才能继续教程。
3. 冻结v1核心可以通过明确v2入口演进，保留source-snapshot与旧检查点可重现性。补推理生产器的状态损坏/范围限制和多对象队列；本批新fieldio只强化消费者，不覆盖所有生产恢复场景。
4. 把五篇候选和Lab154读者页/交互正式集成，按实验结果解释“格式通过但内容错误”。完成构建、公式、导航、本地搜索与必要浏览器/移动阅读检查，正式页计数才增长。
5. 然后World2正文（仍未下载/未读）、混元翻译/专用、其他家族/17方向/Datawhale逐篇与首版公开验收按原目标继续。

本批新读glTF 3.6.1、3.6.2.1/.2/.4/.5、3.7.1/3.7.2.1的文字/代码与绕序段落；不计稀疏accessor、morph/skin、标准全文或引用论文通读。版本复核仍2.0.1/8e798b02。旧审阅/试听授权不扩；0代理/权重下载/API/GPU/云费，私有commit/push，未公开/complete。
