# 系统与应用资料：第 198–200 批交接

日期：2026-09-20。仅研究记录；未改 docs/labs、未运行上游/数据库/API、未发布。

## 本批实际完成

固定 `datawhalechina/all-in-rag@583a61b09869bc3afc4552289171f6ec188f2c76`，新增 29 个来源路径：28 个媒体与 1 个可编辑图源。28 图逐张查看，4 个 SVG 经已有 bundled sharp 以 144 dpi 渲染到 `systems-svg-evidence/` 后查看；预检无脚本/网络图片引用，原 SVG 不改。图源 JSON 的所有顶层值与 78 个元素全部键值逐项全文阅读。下载/SHA 与渲染只是取证，阅读证据在具体条目。

- `systems-batch198-rag-embedding-index-images.jsonl`：11 图。分块、Embedding、MTEB、CLIP、数据库分类、索引/refiner、作者检索样例；其中 Unstructured 首页为产品参考角色。
- `systems-batch199-rag-query-rerank-images.jsonl`：11 图。多表示索引、Text2SQL、step-back、HyDE、逻辑/语义路由、RAG 技术地图、两阶段重排、cross-encoder、CRAG。
- `systems-batch200-rag-evaluation-graph-agent-images.jsonl`：6 图与 1 图源。RAG Triad、Phoenix trace、图增强检索、Agentic RAG、环境变量界面、图谱输出和 Excalidraw 源。
- 对应 `systems-media-context-batch198/199/200.jsonl` 保存引用旁文行号和人工上下文分类。引用前后 3 行只是定点复核，不重复计正文通读。

## 对本书具体价值及限制

1. 先把“用于检索的表示”与“用于回答的原始证据”分开。摘要索引、HyDE 的生成段落都不自动成为可引用事实；图中假设内容甚至与查得文档不同。不要沿用“假设文档完美回答问题”的表述。
2. 重排先有候选集，因此改重排不一定能补回初筛漏掉的内容。cross-encoder 图把 Query+Doc→相关性分数画清楚，但逻辑逐项处理不意味着 GPU 必须逐项串行。
3. 路由图里的 `{database: Vectorstore}` 是示意对象而非严格 JSON；语义路由图选的是 prompt。应让读者先辨别选了什么，再讲格式校验、误路由与回退。
4. RAG Triad 拆开相关性与有依据性，但忠于错误来源仍能事实错误。Phoenix 前景显示执行 OK 与答案错误并存，适合故障定位；父子 span 不能把所有耗时直接相加。图中时间是作者界面例子，不是本项目实测。
5. CRAG 的 Correct 是评估器预测，Web Search 也不保证证据可靠。Agent 图缺预算/失败退出/无法回答分支；评估不足→改写→重检要有边界。
6. 一般图增强检索示意不等于微软 GraphRAG 完整方法。菜谱图谱只是关系模式/输出例，不能证明关系推理效果，烹饪内容不进入本书。可编辑图与 SVG 布局、评分文字存在差异，不能按同名作去重。
7. 理想气体例在固定物质的量、绝对温度乘 2 和体积乘 8 时得到压力比 1/4；它与人物教育的成功例只展示作者示例，不是 step-back 总体优于 CoT 的评测证据。人物/医疗/烹饪等样本文本只按模型输入输出角色阅读，不扩为领域事实研究。

## 新增未完成项

- `docs/chapter6/images/6_2_1.webp`：前景 trace 已看，背景压暗/遮挡及远处微小标识未逐字辨清，保持 `partial`。
- `docs/chapter9/images/9_1_1.svg`：已看整图，关系密集重叠、原节点名有省略，不能逐节点/逐边读清，保持 `partial`。不能靠渲染或 XML 解析宣称完整视觉验收。
- `7_2_1_agentic_rag.excalidraw` 已完整静态读 JSON；未导入编辑器。points 同时类似绝对坐标与 x/y 的组合只记静态格式疑点，未宣称复現导入问题。
- 原图微型表格、示例新闻正文只在各条明确的样例角色范围核看；没有补成独立论文或领域材料通读。

## 复算后的母集状态

运行 `systems-corpus-audit.py`，再运行 `systems-refresh.py` 与 `systems-media-context-refresh.py`：

| 项目 | 数量/结果 |
|---|---:|
| 固定提交母集文件 | 6060 |
| 批次记录 | 3297 |
| 加 39 短提纲后的有记录路径 | 3336 |
| 独立完整教程 | 602 |
| 下载文件 | 3352，SHA 全过 |
| full_text_read 路径（含代码/图） | 2367 |
| non_tutorial / duplicate / partial | 865 / 97 / 7 |
| 未有记录文件 | 2724 |
| 媒体总数 | 2579 |
| 媒体无逐项记录 | 2352（2340 图像类、12 音视频） |
| 未记录且正文引用的媒体 | 至少 1316 |
| 已人工结合上下文分类 | 149 |
| 上下文分类待办 | 2430 |

`systems-refresh.py` 的旧文本队列为 0 只说明其旧范围，不能说明全语料完成。媒体分类仍待逐项进行；预分类文件角色不是最终排除结论。

13 PNG / 200 HTML / 8 JavaScript Notebook 输出的旧载荷盘点、2 损坏 Notebook 格式、39 短提纲、9 未完成上游草稿、3 旧遮挡图、2 GIF 未实时播放、PPT/EMF/外部源码等旧例外全部保留，详见此前母集审计与第 197 批交接。两 GIF 所有唯一栅格帧已看，并不改变未播放状态。

下一步继续 RAG/Agent 教学依赖图，随后按引用上下文区分界面步骤、文字重复装饰、重复资源、输入样例及不可读媒体；不以扩展名或数量清零代替实际分类。整书阅读和发布验收均未完成。
