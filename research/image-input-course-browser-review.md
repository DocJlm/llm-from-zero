# 1601本地阅读与交互接入检查

2026-10-06，root作者检查；不是子代理独立审阅。正式源42,705 B，SHA `77b452ef972c72df550de0faeea986188b636311ab645e86573020a4787add81`。Lab97此前已私有推送至ec848da2；本章采用该实验reference-v1与v2预期修订的真实记录，模型调用0。

静态检查4807b6：8节、6份完整答案、36处公式（13显示式）、10个表、10个代码围栏、4正文内链通过。正式源与候选逐字节相同，1514仅增加related元数据回链。网站目录/ID/related/先修DAG通过，`npm run build`结束b0f9db，133.16秒，226内容页/7导航页；只有既有chunk-size建议。

浏览器使用已存在的本地预览127.0.0.1:4295，独立会话image1601。没有启动外部模型、访问公共发布站或部署。Desktop 1440×1000、mobile 390×844的根文档有效宽分别1425、375（含竖向滚动条），scrollWidth与之相同；无整页横向溢出。六答案均真实键盘展开，展开后全部36公式有正尺寸，无KaTeX错误。桌面1处、窄屏6处超宽表/代码等均实际聚焦、ArrowRight横移后复测，不能只凭overflow CSS说可访问。

ImageInputWalkthrough的数据是14条路线/70阶段的trace原值导出。浏览器逐项检查14条路线的最终网格，G02/A01/C02另检查全部五阶段，共26次阶段状态；核全部可见像素标签、所选位置的样本和末阶段张量，未仅比较DOM元素数量。G09实际点选(3,1)核浮点边界结果；G08窄屏横移、Space选中(7,6)、切路线重置和另一次可见目标鼠标点选通过。

初次helper用带空格的可访问树名字寻找阶段按钮，而真实DOM文字为“5缩放与边框”，定位失败；第二次ref点击返回成功但页面仍为解码，后续张量为null使helper断言失败。两次原调用与状态保留于calls.jsonl，未标成产品已通过。随后改为聚焦当前实际按钮、按Enter、立即核阶段后置状态，再比较值；产品代码未因这个定位器问题改变。定点鼠标点击也另核成功。

最初窄屏网格截图捕捉到自动横向滚动中间帧，所选最右像素只有部分可见。补充等待300ms后实际测量：像素left/right=291/333，滚动区域37/338，完整可见，scrollLeft=66；新截图mobile-grid-settled.png保留，旧图不覆盖。不是依据截图猜测已滚到末尾。

真实读者路径另核：PowerShell三行360字符，页面复制按钮→新空白页输入框→系统粘贴，与Markdown源完全相同；收藏后刷新仍保留，再取消测试收藏；滚动到1300、刷新后书签与scrollY均恢复1300；完整中文标题搜索命中本章；1514上一节/related回到1601、主页/返回均实际完成。实验源码入口准确指向Lab97/IMPLEMENTATION.md。深色主题通过真实开关切换，检查Alpha棋盘与数值显示，再恢复浅色；没有直接改DOM class冒充主题操作。

root实际查看initial、desktop-interactive、mobile-interactive、mobile-formula、mobile-answer、mobile-grid-keyboard、mobile-grid-settled、desktop-dark-alpha、desktop-formula、desktop-answer共10张截图。其它产物存在但不冒称逐图人工看过。阶段报告无console/page errors；calls.jsonl共449条，包含上述1条非零CLI及成功但后置条件未达的调用。reader-story工具输出因打印过多快照而在会话里截断，原JSONL和最终报告完整，采用的结论由结构化结果核实。

会话已关闭（7cace1），session list无活跃浏览器（faee76），原预览PID43960保留。全部实际报告与截图身份在image-input-browser-v1/summary.json，综合接收image-input-course-integration-v1.json。本章及实验独立审阅仍待；此前用户并行授权问题限定1503–1514，后续扩展授权问题尚无答复，没有为16编自行派代理。整书内容/相关阅读/最终公开验收仍未完成。
