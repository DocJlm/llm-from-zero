# Lab96状态故障、启动目录与容量补充v3

2026-10-06。当前源码身份93208d5d1419cdf37642724829e2796503df1db13794663b51ea1089eb0ec257。本文是限定实现/检查记录，完整应用仍缺HTTP/Vue、安装和独立审阅。

## 实际故障与恢复

12份冻结state输入由实际独立进程执行。故障入口只在tests/state_actor.py包装事务/阶段，不进入问题JSON、CLI或HTTP请求。仅检查器新建的临时数据库及其副本会被故意改坏。

- S01/S02分别在BEGIN后、内容/回执写入后但COMMIT前os._exit(73)；重开后笔记修订0、原回执不存在。S03在COMMIT成功后但回复前退出；原回执可查询，同ID再次提交仍为修订1。
- S04在事务内部抛受控异常，真实ROLLBACK成功后才标not_committed。S05另一个只读连接实际持有快照，使COMMIT遇busy并明确回滚；没有换操作ID重写。SQL轨迹区分COMMIT尝试与实际成功，不只看语句名称。
- S06/S07保留已接受尝试/已到达候选原体，重开只标interrupted，不补造草稿、检查或模型请求。恢复耗时取旧进程事件覆盖的下界，并留elapsed_observed_lower_bound事件，不是失去观察区间的精确墙钟。
- S08先由本地替身收全生成请求，父进程在实际grant之后、响应结束前退出。检查器在父子仍活跃时取得SYNCHRONIZE与QUERY_LIMITED_INFORMATION句柄，不按历史PID重找，也没有终止权限。确认网络子进程仍活跃、最终终止，期间业务数据库SHA不变；重开为submitted_unknown、server_cleanup=unknown，恢复生成请求0。首次观察到退出码120，这是退出观察值，不是成功响应或服务器/GPU清理证明。
- S09实际活动writer在准备标记后仍存活，第二进程报workspace_busy，业务库/锁文件身份不变。S10–S12只在副本构造未知版本、一个坏原件字节或缺材料包，特定读取报错并保留坏副本和原库。

这不是断电、磁盘故障或所有OS的耐久性证明。S08的句柄观察辅助程序在本次Windows环境执行；普通应用网络层仍用Python Popen。没有操作无关进程。

## 子进程来源与容量

worker的cwd已固定为父进程实际加载包的目录，并记录launch_cwd。B04把父进程工作目录切到含同名假包的目录，真实生成协议路径仍成功，假包的导入标记没有创建。这证明受测启动路径，不能扩称任意恶意Python环境的沙箱。

修复前的B01六段原文形成21854 B摘录，B02五段含转义字符的原文形成35920 B摘录，都被16 KiB候选上限拒绝；B03两消息21645 B、tokenize体21845 B，被16 KiB起始帧拒绝。完整输入/失败在results/boundary-before-v3，未被覆盖。

CONTRACT-ADDENDUM-v3.md及input-amendment-v3.json补充两条上限：程序构造的extract候选64 KiB、父到子首个start帧64 KiB。模型/fixture候选16 KiB、子到父每帧16 KiB、正文每片4096 B及其他总额不变；原147输入未修改。新包内runtime-extension-limits数据和Schema进入源码清单/启动与doctor检查。没有通过少摘段落、截断材料或放宽模型候选来取得通过。

## 检查原件

| 记录 | 实际检查 | 结果 |
|---|---|---|
| results/state-dev-v1 | 首轮12状态故障输入 | 12通过 |
| results/boundary-before-v3 | B01–B04完整输入与模块遮蔽 | B01/B02/B03失败，B04通过，保留 |
| results/boundary-after-v3 | 同四输入，容量补充后 | 4通过 |
| results/core-state-v3 | 当前核心回归 | 29通过 |
| results/development-state-v3 | 当前源码CLI/边界补充检查 | 12通过 |
| results/worker-state-v3 | 当前worker回归，含超限stdout | 12通过 |
| results/network-state-v3 | 当前网络回归，N29采用v2 | 38通过 |
| results/state-final-v3 | 当前容量补充后的状态回归 | 12通过 |

上述容量批的六份通过报告绑定f9f4666abe44032db3aa16928428ed76c5f857d9dae3f8b5f3bdf73a4e65df1c，均保留。随后补查合法JSON整数写法：top_k=3.0通过当前Schema后在Python列表切片报TypeError，首次失败及输入保存在results/numeric-before-fix-v1。运行层现于Schema校验后才将索引用top_k和网络port转为int，原请求/配置对象及其身份不改；true与3.5仍拒绝。没有放宽Schema或默默截取非整数。

最终六组在同一源码93208d5d1419cdf37642724829e2796503df1db13794663b51ea1089eb0ec257上全部通过：core-state-final 29、development-state-final 13、worker-state-final 12、network-state-final 38、state-final 12、boundary-state-final 4。即采用输入位置91/120、补充检查17；重复回归不增加独立覆盖。新包资源为四份Schema、九份数据JSON；发行包未构建。真实模型、真实分词器、vLLM服务调用0。

## 采用资料与边界

只读进程观察采用Microsoft [OpenProcess](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-openprocess)、[WaitForSingleObject](https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-waitforsingleobject)、[GetExitCodeProcess](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getexitcodeprocess)及[进程访问权限](https://learn.microsoft.com/en-us/windows/win32/procthread/process-security-and-access-rights)的限定小节。实际范围/观察见research/reading/application-delivery-state-api-ledger.json，四份HTML快照身份见research/manifests/application-delivery-state-api-acquisition.json。后来下载HTML只是归档，不另计全文通读；未跟读所有链接/示例，不算新增Datawhale阅读。

全部故障证据来自限定临时库和当前源码，没有用API文档代替执行。独立审阅、HTTP/Vue、21 frontend/8 product案例、包内许可证、sdist/wheel独立安装、1514正文/站点接入及整书公开门槛仍待。
