# Pythia 检查点观察：实际验证记录

2026-09-19。新实验 labs/03-checkpoint-observer；正文 checkpoint-observer.md；模型专题与论文带读分别在 models/pythia.md、papers/pythia.md。

## 实际运行

- 创建隔离 .venv：Python 3.12.10，PyTorch 2.8.0+cpu，Transformers 4.57.6。完整依赖 freeze 见 checkpoint-observer-environment.txt；未更改全局Python包。
- 公开 HF step0 / step3000 / step143000 分支各解析为固定40位提交，版本写入源码和报告；统一最后一步tokenizer。三份 safetensors 权重均实际下载、在 CPU FP32 eager 模式加载。每份参数70,426,624，missing/unexpected/mismatched/error列表均空。未使用GPU或云资源。
- 六条原创输入，英语39/中文66个计分位置；初次联网运行与第二次 offline 重跑，全部输入ID、逐句分数、生成ID/文本与加载报告完全相同（实际字典相等检查）。原始日志保存在被忽略 labs/runs，参考数据复制为 labs/03-checkpoint-observer/results/reference-cpu.json 与 docs/public/data/pythia-checkpoint-observer.json。
- 平均NLL：step0 en10.89212368696164 / zh10.96217068758878；step3000 en5.431880559676733 / zh4.059719201290246；final en5.156220851800381 / zh3.632090944232363。中文zh-file单句在末段由4.2023077011升至4.2428531647。正文明确不跨语言比较能力，不代表完整基准，不要求逐句单调。
- 16-token贪心生成确实出现重复/跑题；正文引述来自完整记录，不人工润色为正确答案。没有将teacher forcing NLL等同生成质量。
- 三组有针对性单元检查通过：手算next-token偏移、uniform/按token加权、微型随机GPTNeoX未来扰动不影响早期logits且库loss与手工对齐一致。测试不下载模型。
- Matplotlib从上述真实记录生成SVG，两种语言分面、离散柱图、共同0起点；不插值虚构中间曲线。绘图不是模型实验必需依赖。

## 边界

只验证该CPU/Python依赖组合的小文本推理与评分；未运行GPU、Mac/Linux安装、训练/续训、完整Pythia/PolyPythias研究。未写硬件性能或内存实测。环境记录只含通用版本，不把用户电脑配置写入正文。

## 本批网站检查

- 目录生成确认10份已写正文，稳定id/先修检查通过；VitePress构建通过。16组既有JS检查通过。
- 实验页桌面1280、移动390宽度检查，标题/13处公式/代码/表格正常；KaTeX错误与Vite覆盖层均0。图片初版手机文字过小，已增加竖排SVG与picture窄屏source，再构建并重启预览后验证currentSrc为mobile版本，页面无横向溢出。
- Pythia模型与带读页移动端：分别35/38处KaTeX（数字对应增补前的那次计数；增补后构建也通过），无错误。带读MDL长公式可聚焦，两次ArrowRight使scrollLeft由0变80，页面本身仍390宽。
- 模型/带读/实验先修及正文跳转已抽查；搜索“检查点”返回新三类正文，点击首项成功到实验指定小节；公开静态参考JSON可读取complete=true及三个正确step。
- 三篇基础课程在390宽正常渲染，先修解析为正确仓库base下路径；变量章深色展开练习答案正常。agent另完成各章代码/边界运行，见foundations-course-validation.md及其后续记录。
- 本批页面浏览器errors/console为空；截图保存在research/screenshots。预览与浏览器会话已关闭。
- 首页访问实际仍为404，五个入口首页尚待制作；本批仅通过上述正文的局部验收，不能说全站导航/完整课程已验收。未创建远端或公开发布。

模型/带读经独立编辑复核修正kappa退化情况、QQ的y=x条件、120k拟合非泛化保证；补Poisson/MDL符号及Attention两位置例子。一个原始评测JSON链接的初稿路径错误已修正，并实际HTTP核得对应ARC字段。
