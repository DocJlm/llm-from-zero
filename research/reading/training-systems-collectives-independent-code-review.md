# Lab71独立静态代码审查

2026-09-20。范围是固定四rank单进程消息模拟，禁止导入/运行作者模块、CLI、模拟消息或真实通信。本轮仅源码/文档全文阅读、Python AST、JSON字段相等及SHA检查。初审发现两处失败记录持有缺口，root已在首次执行前修复；有限复核已闭合。README根编号说明也已窄修闭合。**当前无剩余实现阻塞，可进入root安排的唯一首次固定运行；本记录不宣称模拟或16检查已执行通过。**

## 1. 实际读取与身份

全文读 `training-systems-collectives-execution-design.md`、`training-systems-collectives-independent-design-review.md`、三份实现/config及README。既有collectives notes/design和1209教材由上一明确任务继承，不重新冒称原始NCCL/PyTorch全库阅读。本审查者是1209候选作者，未参与Lab71实现；这里是实现的独立静态审查，不是独立数值复跑。

以下源码为root交接的稳定版本；初次阅读发生于收尾修补期间，草稿身份没有事后补造。先全文读草稿，再读两个sink、Fraction字段、身份字面值的实际修订范围；最终源码内容全部已覆盖。

| 文件 | 字节/行 | 最终审读SHA256 |
| --- | --- | --- |
| `labs/71-distributed-collectives/mechanisms.py` | 8532 / 209 | `8e4852e6c12a91f58d5b8349a6f3abb3305d56e5eb8941e07df26ea39c487a28` |
| `labs/71-distributed-collectives/run_lab.py` | 17647 / 339 | `e97bf9962dd1e0c171f406ef31a80475851ff4347c071b3a88c2aa42d272dace` |
| `labs/71-distributed-collectives/config.json` | 3342 | `2f3f4677bfdedd50e00c3f1b8a2f305a310d257ea81a7a8cd2ef56feec52365b` |
| `labs/71-distributed-collectives/README.md` | 6531 | `bf85ea65997b3ef66586a6fc38ab60a677878d2a573c1e715db4aab06313ba3e` |
| `research/reading/training-systems-collectives-execution-design.md` | 1809 | `d60d1b107e172c546777b0d8069bf07886e8967c158c2fca83d8055cc5caef64` |
| `research/reading/training-systems-collectives-independent-design-review.md` | 13153 | `27b046481a99f1982178bf4667c18727a648ea69e13b30d4ceb473a7ea0b2378` |

README初次全文读取身份为6436B、`98d49427d86eae6c6724ff4088cc24ddcde73e080dd1d539caa11a3fe770b8ad`；随后只改根编号说明。通过当前文本的该句逆替换所得SHA精确等于初读SHA，证明有限差异没有夹带其他段落改动。生成源码身份保持不变。

## 2. 发现与首次执行前的修复

### C1：检查中途失败会丢掉先前已通过项——已闭合

初稿 `check_saved`在函数内部建立checks，execute只有成功返回才赋给report。若第k项失败，前k−1项已得出的记录仍只在函数局部，异常保存无法取得。

最终 `run_lab.py:79,96–99`接受可选checks容器；正式execute在313行直接传 `report['checks']`，每个passed立即追加到driver持有列表。320–324行捕获普通异常后保存同一report，因此此前通过项不再因函数未返回丢失。verify在259行不传sink，使用新局部列表与保存结果比较，不改原报告。只核数据持有关系，未注入失败或运行检查。

### C2：元数据负例中途失败会丢掉已完成负例——已闭合

初稿前三个元数据负例在 `metadata_rejections`局部scenarios中累积，最后一个若意外接受并抛错，前两个拒绝证据无法进入report。最终 `mechanisms.py:192–209`显式接收driver列表并逐项append；`run_lab.py:299`传入report持有的列表。第四个split负例本就直接追加该列表。异常时已完成项可由driver保存；不增加任何消息或负例。

### C3：设计JSON SHA字面值笔误——已闭合

初读草稿发现设计JSON身份字面值多写字符。root修正后，本轮从AST读取 `CONFIG_SHA`及 `DESIGNS`字面常量，与对应四文件SHA逐项比较全部匹配。没有运行 `config_and_sources`来验证，也没有借修复更改原设计/config输入。

### C4：README把所有“根”笼统写作rank2——已闭合

README原16行“根固定为rank2”应限定主例broadcast/reduce；子组 `[1,3]` 的代码路径是3→1归约、1→3返回，根为全局1、组内0。`mechanisms.py:170–181`本身正确，不应为措辞问题新增算法分支或检查组。已反馈root仅修读者说明；最终闭合见末节。

## 3. 固定机制和参照关系

- **不可变轮初状态。** `mechanisms.py:10–30`的frozen Cell只有整数与tuple来源，`cells`内外均为tuple；combine检查原始(rank,坐标)不重复且坐标一致。75–117行先令old指向不可变state，完成全轮send后才在独立new行列表交付，最后重建tuple。saved_rows另外构造可序列化字典/列表，不保留可变行的未来视图。
- **环归约与收集分开。** 归约三轮发送/接收索引符合封版设计，来源数量依次2/3/4；中点用state[r][r]保存归约分片。收集检查发送片准确含四个rank该坐标，接收直接赋值，未把完整和再次加到旧部分和。一次ring同时提供reduce-scatter/all-reduce，没有第二次机制调用。
- **独立参照。** `run_lab.py:91–95`按原输入的列定义求和，与固定纸面和核对；101–140行分别核六原语输出/准确来源顺序，未调用ring索引helper生成预期。142–193行检查保存消息对应轮初值、合并来源/数值、收集复制、每个快照cell的原始贡献和、中点与终点。这里读取记录并做整数关系检查，不产生新的消息轨迹。
- **变长与零包。** `mechanisms.py:138–167`核16条split配对，逐source按目标顺序推进offset，保留零项pair但不发送空payload；自包记remote=False，输出按source遍历顺序组成。`run_lab.py:221–234`核split矩阵/固定接收值顺序、全体来源守恒与6远程/2本地行。没有扩成router、专家计算或真实后端零包支持测试。
- **子组巧合不只看值。** `mechanisms.py:170–181`从原输入拿全局1、3的Cell；两个方向消息保持这些来源。`run_lab.py:208–219`核成员、local/global映射、输出只属于成员、每坐标准确来源集和除数2，并保存子组Fraction均值。即使子组和与world和相同，也不会仅凭这份相同值判定成员一致。
- **预算。** 代码只有七个算法函数各一次；固定远程路径为3+3+24+12+12+5+2=61，ring是初始加六轮末共7快照。按源码纸面计还会记录11个本地自副本，因此全部消息记录预期72，不能把72误判成超出61远程预算。这是静态预期，不是本审查的执行计数。16项由12个结果/关系类别与4个元数据拒绝项组成；Fraction保存只是已有检查输出，不增加机制调用。

保存核验是选定关系核对，不是对任意联动改写report、清单与来源的安全鉴定，也没有宣称逐字段完备的通用schema验证。README保留这一界限，本轮没有扩展篡改矩阵。

## 4. 保存、失败和只读入口

`run_lab.py:264–281`先做只读来源预检，再以`exist_ok=False`创建新结果目录，写输入/来源/起始报告，最后才动态导入机制；已存在目录不会触发模拟。HERE/ROOT按脚本位置解析，来源不依赖调用cwd；结果目录由CLI参数明确选择。

每阶段先把attempted/completed记录放入report，再保存；消息sink与ring快照sink直接引用driver容器。函数返回后写入phase结果并标completed。普通异常进入320–324行时，已完成阶段和正在进行阶段已产生的共享消息/快照、以及修复后的检查/拒绝记录都可随report保存。函数尚未返回的局部中间对象不全部承诺保存；磁盘失败、强杀不在保证内，README96行明确说明。

simulation的completed在七阶段和元数据检查完成后设为1，随后结果检查仍可失败；最终status必须待16检查和来源复核完成才成为complete。因而“机制已经做完”和“整个结果包通过”仍是两个状态。artifacts写入若失败会进入异常路径，不能由先前某次complete写入推断最终产物成功。

`verify`247–261只读来源身份、三份保存文件字节/SHA、保存config、manifest与report绑定，再从已存数值重算16项关系。它不调用execute、Messages或任何机制函数；动态importlib只位于execute中。verify不从结果目录加载Python，也不重写报告。不能将它称为另一次真实通信或独立生成61条消息的复现。

README不是生成源码身份项，后续更新运行状态不会静默替换历史mechanisms/run/config身份。自带SHA证明绑定，不单独证明任意恶意篡改不存在。

## 5. 本轮实际工具范围与结论

两份Python用 `ast.parse`通过，没有import或exec作者代码。AST扫描业务assert均为0，关键约束使用普通if/ValueError，不因Python优化模式自动移除；本轮未运行任何`-O` CLI。仅有标准库imports，没有Torch、multiprocessing、通信后端或网络调用路径。

config经JSON解析，与已封design的13个固定内容字段逐项完全一致，budget只从原 `budget_if_approved`移为现行 `budget`，值未改变。另核config及三份设计字面SHA，源码/README/设计文件SHA只读获取；没有生成任何消息、求和结果、Fraction运行结果或模拟报告。

实际模型、机制调用、CLI、标准库消息模拟、真实通信、多进程、GPU、训练、差分、计时、随机扫描、故障注入均0。没有读取尚不存在的结果来冒称16检查通过。仅新增本审查文件，未改源码/config/README、设计、旧记录或Git。

## 6. 最终文档差异闭合

README16行已改为“主例的broadcast和reduce以rank 2为根；子组[1,3]的SUM先归约到全局rank 1，再把结果传回rank 3。”本轮只读该段并作单句逆替换的字节身份检查；新README6531B、SHA见上表，前三个生成文件SHA均再次确认未变。C4关闭，不影响原固定算法或预算。

至此可进入root安排的唯一首次固定模拟；独立静态审查不替代该运行、保存核验及结果审读。不需要额外输入、随机例或故障矩阵。审查文件封版并停写。
