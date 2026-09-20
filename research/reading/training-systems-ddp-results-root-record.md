# Lab72实际执行与root接收

2026-09-20执行，2026-09-21凌晨整理。首次Windows失败及独立失败审查已经push 2fa8f7c；Linux一次补采范围也在此提交中提前保存。生成三源与五合同未改，最终driver35803B，SHA26e852cdec28a8ed4124e79f58cbfac1c4a1697783eecf22e3982aab564ee582。

## 环境准备与唯一补采

现有WSL Ubuntu24.04中在被忽略的.venv-ddp-linux建立隔离环境。pip install仅一次，官方CPU索引torch==2.8.0+cpu，成功退出0。pip freeze --all只读返回：filelock3.32.3、fsspec2026.7.0、Jinja2 3.1.6、MarkupSafe3.0.3、mpmath1.3.0、networkx3.6.1、pip24.0、setuptools78.1.0、sympy1.14.0、torch2.8.0+cpu、typing_extensions4.16.0。安装不构造模型/进程组；未安装NumPy。

2026-09-20唯一Linux完整CLI从仓库运行原run_lab.py，输出results/reference-linux-v1，退出0，status complete，10F/10B/6step。父进程和两个worker各有一次NumPy不存在的Torch导入警告；模型不用NumPy转换，不因此新增依赖或重跑。Gloo两worker都报告连接到1个peer。

保存环境Python3.12.3/GCC13.3、Torch2.8.0+cpu、cuda null、Linux6.18.33.2-microsoft-standard-WSL2 x86_64/glibc2.39，threads与interop均1。平台信息只在维护/结果中记录，不把用户设备配置写进读者正文。

成功包13文件，run4177B SHA61be798ec6d546baf714221c0e9cf785876e95f859663eea4b44e330ac62cb73，sources1599B SHAd79b70d8ea995680d041fac7249312d4abdb79f7beaa92e490771c7fea087432与首包相同。原始artifacts绑定其余12文件，另由结果freeze绑定artifacts本身。旧reference-v1八文件未覆盖。

## 核验与阅读范围

仅一次成功包verify：WSL cwd /tmp，Python、脚本、结果目录均传绝对Linux路径。退出0，new_model_calls=0，new_communication_calls=0，返回上述run SHA。未将Windows失败包交给成功verify，未在Windows运行Linux URI核验。

root完整读run/artifacts，另读三个progress去除case数组后的环境、事件、计数、状态和清理。第一次输出误含case导致截断，不冒称root手读全部case坐标；独立审读者随后核全部保存数值关系。数值比较由本次运行/只读verify及独立结果审查分别负责，无再次CE求值、autograd或模型调用。

actual_completed：10F、10B、6step、6model构造、4DDP构造rank调用、4显式分母归约rank调用、2group_init、48CE位置、22有效目标呈现。各attempted=completed。worker833/834各退出0、alive false；未超时，无terminate/kill。各group_cleanup complete，父目录/tmp/llm-ddp72-h_f_3bqx清理complete，FileStore开始不存在，未用TCPStore。

两rank全部坐标相对于独立参照的最大绝对差相同：A梯度2.0816681711721685e-17、更新8.809142651444724e-20；B梯度6.938893903907228e-18、更新8.131516293641283e-20。只支持两固定案例的CPU真实同步/更新等价，不支持GPU、吞吐、成熟bucket重叠、额外空组分支或恢复训练结论。

累计不抹掉失败：Windows已完成2F/2B/2step、11目标、24CE；Linux10F/10B/6step、22目标、48CE；两次共12F/12B/8step、33目标、72CE，四次worker启动尝试。不是单一模型连续8步。新的独立结果审查和1210网站验收尚在进行，先保存原始成功包。

后续接收：独立审查10158B，SHAab419472c7d9db60cf9a5b6b17eba9d971eb716673d1789eeeb26dc458066218，root全文读完。审查只读现存JSON全部数值/身份，432组梯度和更新比较及SGD关系、初值/空rank/退出清理均无阻塞，0新CLI/模型/通信。原成功包先push fa0878b；本次不因补维护记录再执行。1210最终网站验收另在training-systems-ddp-site-review中记录。
