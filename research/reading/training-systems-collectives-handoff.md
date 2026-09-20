# 1209 通信原语一手研究交接

日期：2026-09-20。本轮研究/设计完成，尚未制作正式教材或Lab，等待root接收。仅新写授权的`training-systems-collectives-*`与忽略的上游缓存，没有修改docs/labs、公共台账、Git或已冻结资料。

## 交付

- `training-systems-collectives-notes.md`：从四rank数组解释broadcast、reduce、all-reduce、all-gather、reduce-scatter、all-to-all；组映射/root、shape/splits、sum与平均、在途buffer生存期与等待、ring字节账、tree限定、NCCL-tests带宽口径；附精确源行与后续章节边界。
- `training-systems-collectives-reading.md`：继承CS336/Datawhale笔记与本轮新读范围分开；逐源码范围、10张原图观察、未读边界。
- `training-systems-collectives-acquisition.json`：30份取得的原始文件/图身份、实际URL、失败下载与版本解析方式。缓存另有10份正文提取文本，共40个文件；均由freeze逐文件校验。
- `training-systems-collectives-design.md/.json`：四rank标准库消息模拟，仅设计。六原语、一条6轮ring轨迹、子组与不等长/零包；固定16项检查、61条远程消息、7个ring快照、0训练/抽样/差分/真实通信/计时。另列可选2进程Gloo和2GPU NCCL复现条件，不以此授权执行。
- `training-systems-collectives-freeze.json`：本轮交付、缓存、继承材料身份及静态检查边界。冻结文件自己的SHA由最终交接消息提供，避免自引用。

## 采用版本和实际范围

PyTorch2.8.0固定`ba56102387ef21a3b04b357e5b183d48f0afefc7`：distributed文档所用段、Python六原语/API相关函数、Work.hpp全文、NCCL/Gloo后端必要实现选段及两个默认op声明。不是整个distributed库已读，也没有导入这些代码。

NCCL2.27.3档案的collectives/streams/p2p/inplace/groups/API collective页面正文与全部示例已读，types只取记录的选段；五collective图逐张看。官方源码`v2.27.3-1`解析到`72d2432094d6ae36abd6e511c3a16a2d052dbf94`，只读all_reduce.h的runRing/runTreeUpDown完整部分与紧邻开头，不读全内核/拓扑库。

Sylvain Jeaugey 2019-02-04官方NCCL2.4博客作者全文/代码/参考目录、五编号图已读。页头另缓存图未单独看，不算图阅读；网页后加AI摘要不用。2009双树论文和博客其它外引未读，本研究不采用其独立证明；ring/tree依据官方工程说明、已读实现和本书手推，不冒称新读论文。

NCCL-tests `b4d5beebca8a76cf01335f724d154b9b9d394d96`的PERFORMANCE.md全文已读；其它计时实现未读，工具未执行。固定文档版本不是当前环境GPU依赖声明。

## 会影响后续落地的四点

1. **Gloo2.8已实现reduce-scatter**，不能沿旧印象说不支持；但固定源码两条路径设置`arOpts.reduceOp`后没把它传给allreduce，头文件默认SUM。这里只做静态证据，不跑错误例。初次真实设计只用SUM，且说明其clone/allreduce/chunk实现不等于理想ring流量。
2. **不等长all-gather不是跨后端统一保证**。Python文档说支持，Gloo固定实现仍检查同shape；NCCL对应分支通过多个broadcast实现。CPU初次复现采用等长；不等包长用明确的all_to_all_single splits设计。
3. **wait与生存期要分层解释**。CPU wait等完成；NCCL正常路径让当前CUDA流等待，blockingWait/timeout/barrier另有CPU阻塞。`is_completed`文档概括与固定NCCL结束事件查询有差异；不将入队/完成/成功混成同一状态，不做竞态试验。保活/recordStream不赋予用户改写在途别名的许可。
4. **带宽定义固定分母**。ring每rank单向`2(p−1)M/p`，本手定例48B；send+recv与全组量另算。NCCL-tests的all-gather/reduce-scatter的S按完整数组，而不是小分片。逻辑字节、校正busbw和物理线缆流量不混写。

另有两处官方示例笔误与一处量纲/布局笔误保存在notes中，未扩成产品错误清单，不影响采用正确签名/分母作教学。

## 检查与未验项

实际操作只含阅读、检索、下载、HTML正文抽取、图片查看、JSON结构读取和文件SHA。下载最初有两条错误路径404与一次GitHub API限流403，已记入acquisition，没有遗漏成“全文已读”。

本轮**没有执行任何标准库数值模拟**；设计里的和值、消息数、字节数都是纸面预期。没有Torch/NCCL/MPI导入、前后向、优化器、多进程/集群、真实通信、benchmark、CUDA探测、安装或Git。没有可报告的实验通过率、延迟或吞吐。

最终静态核查仅核JSON可解析、30份原始来源身份、40份缓存身份、授权交付文件存在和字节身份，以及已有继承来源存在。数学说明由作者纸面检查，后续若实施，由root批准设计后再做程序/独立审查；不把本轮研究冻结说成实验验收。

后续建议：root可先接收研究包并备份。需要1209候选时按design的逐节顺序展开；需要模拟或真实通信时再授权路径与有限执行。1210DDP、1211状态分片、1214EP只继承原语合同，不因本轮读过资料提前制作整章。本代理交接后停写，不创建Lab。
