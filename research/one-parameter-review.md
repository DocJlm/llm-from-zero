# 一个参数样章与实验检查

日期：2026-09-19。范围为两个新增原创正文、一个 Vue 交互组件与标准库 Python 实验，不能作为整套首版或全站验收。

## 内容与数值

- 课程页：`docs/zh-cn/course/01-understanding-models/model-parameters-training.md`。
- 实验页：`docs/zh-cn/labs/one-parameter.md`。
- 完整程序：`labs/01-one-parameter/train.py`；浏览器数学模块：`docs/.vitepress/theme/utils/one-parameter.mjs`。
- 训练数据明确构造为 (1,2)、(2,4)，模型 y_hat=w*x，MSE=2.5(w−2)^2。更新率0.1时误差乘0.5，损失乘0.25。收敛范围0<rate<0.4只针对该函数。
- 课程包含可选有限差分→导数→收敛条件推导，零先修读者可先用四则运算和浏览器。另有模型结构不足的反例：目标(3,5)时单参数最优w=2.6、loss=0.1。
- 没有把教学轨迹标为语言模型训练实测。Python JSON是实验日志，不声明能恢复训练；CLI每次从初值开始。没有下载、付费API或GPU训练。

## 实际执行

- `npm test`：14组通过（8组显存、6组本实验）。包括中央差分检查梯度、解析已知结果、学习率边界、结构反例和输入/溢出错误。
- `python -m unittest discover -s tests -p 'test_one_parameter.py' -v`：4组通过。含Python/JavaScript逐步结果一致性，非有限值CLI失败。
- 实际运行默认4步：w=1.875，loss=0.0390625，梯度−0.625，输入3时输出5.625，与正文表格一致。控制台表格显示六位小数，精确值保留在JSON。
- `npm run catalog`：3个已写页面的ID/先修验证通过，不包括未写目录。
- `npm run build`：最终构建成功，无KaTeX警告。早期中文句号在数学环境造成警告，已移除。

## 浏览器验收

使用 `vercel:agent-browser-verify` 和 `vercel:agent-browser`，CLI0.38.1。VitePress预览只绑定127.0.0.1:4173，浏览器会话与预览服务已关闭。

- 两个页面能直接加载；课程到实验链接用键盘Enter验证，实验先修链接点击返回课程。一次自动化点击多行链接的外接矩形中心未落在实际文字区域，改用聚焦+Enter验证通过；未记录为应用导航错误。
- 默认训练四次：w=1.875，修改推理输入3→5时输出5.625→9.375，步数与w不变。
- rate0.5训练五次：w=17.1875，loss=576.650390625；图外点隐藏并明确提示，计算值保留。
- 清空推理输入显示“请输入一个数字”，没有NaN输出。
- 默认训练15步，小损失显示为9.313e−9，非错误的0；20步后两个训练按钮禁用，参数1.99999809，损失9.095e−12。显示有舍入说明。
- 课程渲染52个KaTeX元素，0错误元素；无Vite错误覆盖层、浏览器错误或控制台警告。
- 桌面1264宽、窄屏390×844，亮/暗主题截图人工查看。窄屏文档scrollWidth=390，交互表格默认clientWidth/scrollWidth均308；长数字可在有键盘焦点和标签的表格区域内横向滚动。
- 修复了复用主题表格min-width:100px挤压图形的问题；两列改为minmax(0,...)，组件单元格单独设置min-width:0，窄屏垂直排布。
- VitePress preview在重建后仍服务旧内存快照，重启预览后确认新CSS/文本再截图。未把旧截图当新版本验证。

截图：`one-parameter-desktop-top.png`、`one-parameter-desktop-lab.png`、`one-parameter-mobile-controls.png`、`one-parameter-mobile-plot.png`、`one-parameter-mobile-dark.png`。`one-parameter-link-debug.png`仅为排查自动化点击位置的中间截图。

## 仍需后续整体验收

详细目录与其他章节尚未制作齐全；全站首页/各入口导航仍不能算通过。当前只验证这两个页面的正文链接。完整先修顺序、原始资料交叉链接、独立技术/编辑审校、书签/阅读设置全流程、实际屏幕阅读器、所有设备及全站搜索留待后续。仓库与Pages尚未公开。

## 同日配图补充检查

原检查后新增一张内置 imagegen 生成的原创训练/推理插图。重新构建后实际验证图片带仓库路径加载、手机排版、点击放大和 Escape 关闭，检查结果及制作来源见 `illustrations-training-inference-review.md`。代码绘制的数值曲线与这张概念插图区分记录，不互相计数。
