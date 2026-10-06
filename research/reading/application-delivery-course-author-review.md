# 1514完整候选作者审校

2026-10-06。审阅者root，与候选作者相同，不是独立审阅。对象为`application-delivery-course-candidate.md`八节、六题及全部解答，64540 B，SHA-256 `8f8a290bd017454d8454449df23aefd469a6bf12824c99da24025f32f2268f07`。未正式接入、未构建书站、未在浏览器渲染本章。

## 写作与核对范围

本章依据当前Lab96实现和已完成安装检查写成，而非把早期设计文件的“未实现”状态照抄进读者正文。实际核对CONTRACT/ADDENDUM-v3、CLI、MODEL-DESIGN、PERSISTENCE/NETWORK，读取当前retrieval.py和checking.py全文、cli.py采用范围、Runtime事件/恢复/接收/保存/审核/重算的具体方法，以及course-pack全部14文本和model-design八题。错误猜测的两个文件路径读取失败后，已用实际路径读取；不算成功来源。

候选所有文字在本轮逐段写入；606998另实际回读§7–8及练习开头，e54d83回读§5尾部至§7开头。这里不把脚本读取全文或正文写入称为新增上游全文通读。

| 部分 | 核对与保留边界 |
|---|---|
| 1 | attempt完成、完整响应、机械接受、语义支持、笔记提交和页面确认分开；HTTP/CLI引用同一对象。cancelled不推导服务器已停。 |
| 2 | wheel与源码构建分开；普通运行无Node；工作库独立。doctor可ready但workspace不存在，init不覆盖。单写者与只读并存按实际入口描述。哈希不被写成发布者认证。 |
| 3 | 先范围过滤再统计N/df/平均长度；原文码点位置、UTF-8字节与模型token分别说明。BM25参数与tie-break对应源码。榜单不等于实际材料包，token预检不承诺请求间配置永不变化。 |
| 4 | extract/replay/generate、64 KiB摘录与16 KiB模型候选区别正确。六层次序对应check_candidate。JSON反例结构有效、引文真实但主张相反；语义由作者判读，不由Schema自动评出。保存/审核快照与新回执边界对应Runtime。 |
| 5 | 自定义事件不称OTLP，span/阶段passed不替代业务判断。恢复elapsed是观察下界，可能为0而非完整耗时。4 B取消原件与首轮超时来自原installed-browser结果；模型0。 |
| 6 | recompute按实际实现强制extract，replay是作者输入；没有把它写成模型重试。当前授权仍核历史/原件/回执，缓存仅为扩展设计，旧答案不能冒充新资料。 |
| 7 | 四profile×八题=32计划，六生成/配置=24计划；无资料与隔离控制单列。HF三项为设计，当前适配器是vLLM；固定修订、模板、预算、EOS、dtype、采样/分母、完整run分片范围明确，未造模型结果。 |
| 8 | PowerShell读取实际draft_id并保存UTF-8无BOM JSON；原ID重查不重写。公开书站与公开助手服务分开，托管API只列待选定合同，不给伪运行命令。 |

## 六题

1. 同版本异归档与缺Schema定位发行边界；不能用源码路径回退冒充独立安装，不要求删库或重跑模型。
2. 完整200/stop/机械通过不消除语义反例；父span结束不证明子工作停止，保存无确认保留未知。
3. 总180 ms、子段70+90+30=190 ms、交叠50 ms、并集140 ms、余40 ms；末尾20 ms不擅自命名。不同进程单调时钟不直接减，不能推CPU利用率。
4. show/history、recompute、replay、新ask --generate分清；O查询返回过去提交，不新建O2。
5. 改资料、撤权限、改词表、查询原操作分别处理；完整缓存键不替代当前授权。
6. 提供可执行安装/新问题/保存方法与重复键失败练习。实际运行见下；预期失败保留，未填写虚构UUID、耗时或模型质量。

## 实际检查

- `8339b0`：静态检查通过，`research/application-delivery-static-candidate-v1.json`。元数据ID/order/先修标题链接/related/代码入口、8节6题、14表12围栏、21公式（6显示式）、1 Mermaid源图、相对内链与现存目录均核。仅解析公式与源图包装，不声称Mermaid或details已在浏览器显示。
- 静态检查首轮`87a157`因检查器写了`generate_response`而没有找到4 B原件；`416c48`实际查明字段为`generation_response`，修正检查器后通过。应用、原件和期望字节未改，不将此记作程序缺陷或新取消检查。
- `f1d203`：唯一JSON候选经冻结`ModelAnswer` Schema通过，检查器Python AST通过；Schema通过不替代作者语义判断。
- `22eb4b`：从v6 wheel在新临时目录创建venv，清除PYTHONPATH/PYTHONHOME，实际执行正文提问与完整CLI保存段、练习新问题、适配后的保存段、重开读回和重复键失败段。实际导入路径在新venv内。安装/提问和保存的输出原件、脚本与退出码共19产物84880 B保留在`application-delivery-course-cli-v1`。
- 练习实际新尝试`attempt-3eb25ce9567e4bc5855b4f945361dbbc`；失败重放`attempt-8f6b6bb093be4ec7bf2e36b8744677c6`。失败CLI1、parse/duplicate_json_key、后续层not_run、draft=null；读取原件81 B/SHA `40e842fe14797904c696d21f581514307c78d31ee2bcfcf376de85623abac53c`。新笔记`reader-note-one`修订1与`reader-save-one`回执一致。
- 该命令检查省略交互serve行与源码构建段，没有再次启动浏览器/HTTP/模型；这些路径沿此前真实包检查记录，不冒称本轮重跑。安装仅有pip升级提示，其他stderr空，未顺手升级pip。
- `023b8a`核147原冻结输入不变、当前候选/驱动/采用wheel身份与实际输入相同、失败body_base64解出字节和SHA相同、19输出身份与临时目录实际已移除。合并验证`research/application-delivery-course-validation-v1.json`。

Google SRE、OpenTelemetry与PyPA沿既有固定接读；本轮web只复核有限段落，范围另在validation记录，没有增加全文计数。Datawhale新增全文0，模型/真实tokenizer0。`346134`核仓库仍PRIVATE。

提交检查32c1f9在两份执行原件发现格式空白：第三段实际执行的ps1末尾空行，以及PowerShell Format-Table输出中passed后的对齐空格。原件按实际字节保留，未为通过空白检查改写；其余提交文本执行排除这两个精确路径的空白检查。

## 接收边界

完整候选及作者检查已具备，独立代码/全章审阅仍待。正式接入时移除候选维护注记，补相应导航/双向互链，做正式静态检查和唯一必要构建，再做桌面/移动、六解答、公式/图、代码复制、搜索/收藏及横移检查。1510–1512实验入口互链、旧章与Lab94/95独立审阅、16/17编、家族和完整阅读/公开首版均仍属原Goal。不能把本次私有备份标为整书验收或Goal完成。
