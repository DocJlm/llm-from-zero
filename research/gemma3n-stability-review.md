# Gemma 3n 与预训练稳定性：root 集成审校

2026-09-20。本批五页完成首轮内容与局部网站验收；整书及公开首版仍未完成，未发布。

## 全文与代码

root完整阅读Gemma3n模型/官方资料带读/实验三稿及18题解答；805/806两稿及12题解答。Lab38三个Python文件及README、作者机制阅读/源码范围与交接全文已审读；Lab39 stability.py、check_examples.py、verify_saved.py、README、交接及作者验证入口全文已读。作者冻结源码、结果与稿件保持原样，只复制正式docs后作排版及两处中文修正。

Gemma3n带读采用协作者真实全文阅读的MatFormer v2 30页、AltUp v2 19页、LAuReL v4 11页及选定实现证据；root审读完整研究笔记，不冒记root重新逐页读完这60页。旧Gemma3n官方图文/代码已读记录继续按原scope。原论文与Gemma修改版的active输入、PLE注入、RMS路径保持区分，没有将匿名论文模型冒充3n消融。

805/806保留高学习率无自然NaN、开发NLL更低以及生成错误。两个分支总目标1920相同、新域曝光1920/960不同；结果只支持固定开发材料上的方案比较。上游参考Smol/PyTorch是明确范围的部分阅读/复用，不新增论文全文数。

## 实际检查

- Lab38作者146冻结路径（23成果+123缓存）、15来源和90旧冻结路径核SHA；纯记录核验与重新运行分开。
- root实际从仓库外执行27测试、重新运行CLI，输出与reference完整JSON相同；已有结果拒覆盖且SHA不变。`reading/gemma3n-topic-root-check.json`保存新执行日志。
- root另写NumPy逐位置/逐通道AltUp与PLE，3种固定输入各两机制，共6组前向和99个参数/输入中心差分。前向最大3.33e-16，梯度最大2.96e-9。只验证原创CPU机制，不运行模型权重或端侧计时。
- Lab39作者39冻结文件SHA核验。root实际运行4正文Python块、22行为检查、10次末步原文锚点评分、560行CSV预算/学习率、4条真实磁盘23+37全状态恢复。最后AdamW独立公式最大误差float64约2.96e-15、float32约1.17e-6；同路径恢复严格相等。记录`reading/pretraining-stability-root-recheck.json`。代码块在正式稿中未改变。
- `plot-pretraining-stability.py`由固定report生成80点相对更新与28点新旧开发NLL图；两个PNG原图实际查看。未平滑、伪造采样点或择优种子，来源SHA及产物SHA在`pretraining-stability-plot-provenance.json`。

## 网站

116篇+7导航页。第一次build23.85秒，四处宽公式分行后最终build23.84秒。未改JS/Vue，沿用此前27项JS通过记录，不重复运行无关测试。

390×844手机：五页244处数学没有KaTeX错误或显示公式超宽，30个summary实际DOM点击展开。三个806表格在各自可滚动区域内，页面宽390无横向整体溢出。图片加载正常。`gemma3n-stability-browser-final-4207.json`为最终结果；同名final.json是旧预览缓存返回旧资源的失败记录，保留。已关闭4206并重开4207，读取新构建后四处问题消失，不以旧缓存结果冒记修复成功。

真实操作验证806上一节→805；中文“重放”搜索命中新章并点击到“真实结果：新域下降，旧域怎样了”锚点；Gemma模型→带读→实验通过相关入口真实点击。继续预训练图点击打开图片查看器，再点关闭；使用导航里的主题开关切深色。手机深色图/缓存公式、1440×1000桌面缓存公式/侧栏/页内目录完成局部检查。桌面页宽1440、无数学错误。

实际查看：五个新增页面手机顶部、搜索落点、继续预训练图手机浅色/查看器/深色、Gemma缓存手机深色/桌面练习区域/桌面公式，共12张浏览器截图，另两张独立生成图。截图位于`research/screenshots/`，本批文件前缀review-…gemma-3n、review-…training-stability/continued-pretraining、gemma3n-…与stability-…。

浏览器与4206/4207预览已关闭。本轮不涵盖全部既有页面重新浏览，也不代表17编、模型全家族或Datawhale全部媒体已完成。
