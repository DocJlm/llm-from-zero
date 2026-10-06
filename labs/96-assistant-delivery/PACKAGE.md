# Lab96分发与读者闭环验收

本文件规定交付条件，当前没有构建或安装结果。Python包以src布局由setuptools84.0.0构建，前端build1.6.1使用默认sdist→wheel；网页以Vue3.5.29、Vite7.3.6、plugin-vue6.0.9构建。普通wheel用户无需Node；源码重建者需要锁定的Node/npm环境。

## 必需发行成员

- Python运行模块及console script入口；配置、严格解析、检索、打包、检查、状态/笔记、CLI/HTTP与受控网络worker。
- schemas/app.schema.json、vllm-wire.schema.json、vllm-profile.schema.json。
- data/course-pack、default-policy、default-config、retrieval-config、limits、prompt-template、replay-fixtures及vllm-profile.example八JSON。
- web/index.html及其全部本地JS/CSS/字体/图标资产，不引用在线Vue或作者Vite端口；发布时生成精确资产清单及SHA。
- 包内LICENSE/第三方依赖许可、实际采用的easy-vibe衍生组件来源与修改说明；模型权重、上游快照和密钥不入包。
- package-manifest.json列每个实际代码/数据/网页/许可成员的路径、字节数、SHA，不包含自身以避免循环；自身身份在构建报告外层保存。

源码分发另带ui源、自己的package.json与package-lock、Vite配置、构建脚本、pyproject/README、合同和作者检查代码。运行包不带fixtures中的预期断言，也不搜索research/旧Lab/results。显式replay用的数据原件可以入包，但不能给extract/generate查表。

## 构建检查

在新暂存目录先用锁文件构建网页；把产物复制进指定包资源目录，并计算清单。构建文件不得依赖仓库根node_modules。生成sdist，再从它生成wheel；读取两归档实际成员和依赖元数据，确认每个清单对象存在、SHA一致、没有多带.references、数据库、令牌、权重、虚拟环境和历史结果。构建成功本身不能证明运行资料齐备。

从生成的wheel安装到新venv，在与源目录无父子关系的工作目录运行doctor/init。正常运行不回到仓库找文件。记录实际Python、依赖版本、命令/退出码、归档及代码清单身份；不要把pyproject声明当成安装证据。不将依赖锁定或一次运行推为所有OS/硬件兼容。

## 真实用户闭环

1. CLI创建任务，输入一个冻结题包之外、由验收时实际提供的新问题；得到实际检索片段和原文位置。
2. 使用原生保存入口保存待审/摘录笔记，关进程并重新打开，查看相同note_id/revision/receipt。
3. 启动本地Vue页面，粘贴本次令牌，打开前述任务，查看同一attempt及来源；再提出另一个新问题。页面不传隐藏fixture_id。
4. 在页面查看实际阶段、原体/错误和笔记，保存成功提示以Receipt为准；服务失败时不显示伪造90%或模板答案。
5. 导入一个新文本，再通过普通查询命中它；更新/撤权后检查旧视图历史/遮盖与保存拒绝。
6. 用1440×1000和390×844检查新建/查询/资料展开/草稿/保存/历史/审核/失败入口；键盘可访问，焦点清晰，根页面无水平溢出，超宽原件有可操作滚动区域。
7. 验证源码链接、课程1514入口及书站导航衔接；本站仍通过VitePress构建，完成后再做相应限定浏览器检查。

这些检查必须操作真实安装产物和浏览器，不用组件代码存在代替。截图、受限原件、启动会话与关闭状态保存；令牌在报告中遮盖。模型接口替身结果只进入协议报告，CPU/单GPU/多GPU的真实模型质量和资源另按MODEL-DESIGN记录。

## 有意失败也保留

以复制后的发行包/专用临时工作目录构造：缺一个Schema、缺课程数据、缺JS资产、未知DB版本、坏记录摘要、正在被另一writer使用。诊断应给实际缺失成员或阶段，不删除用户目录重试。保持一份原始完好归档，坏包不替换正常分发。

发行清单最终成员只有在实现及网页构建后才能知道；当前的必需清单是验收约束，不填写不存在文件的假hash。完整首版验收前仍只私有备份，不启动公开站点。
