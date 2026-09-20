# Lab76 首跑前的独立源码审读

2026-09-21，root。实现作者为 `/root/olmo_lab_review`；root没有编写本Lab源码。本轮逐文件全文读五Python、config、README及作者check/handoff，结合此前完整读过的固定design/notes/reading与独立设计审查。没有import、CLI/help、派发、矩阵、Y/L/梯度或Torch执行。

七文件字节/SHA由标准库逐一核同最终handoff，五Python AST通过。candidate SHA `d5e8bf8df933eda5a135ceb6a6d0ae3367dcd8fd4d1d2e17f4010b03dae12e49`，reference `b6a9b0e636f82a8db80b381158ca559fde5a601bf0243cfedf9a0575234e37c9`，checks `8f349a05afebe9746da4a492da4f5a48daf296fa724d9931fc5f045f86bd700c`，run `46d362a1049678d0e7dd092c6719aeb0d591f35e0982d1bc2631997c59f66496`。完整身份保留原handoff，不修改其来源。

## 审读结论

未发现首次固定运行前的阻断问题，按唯一fixture执行即可：

- candidate先实际source打包，再按split拼接目的端、应用专家排列；返回使用两个独立inverse和来源split，最后多对一SUM。第二层owner0非自逆，代码不借source偶然自逆偷换。
- W的out/in方向正确；前向乘门权一次，返回不再乘。反向发送未加权G，使用缓存X/门权形成weighted_g，再用于dW外积和W转置乘g。参数梯度在expert累积，dX在原token累积，没有额外mean。
- reference独立P_LITERAL、完整16行einsum与一次autograd，未用candidate helpers；空expert3仍在完整图中，不把None变零。候选只处理8行且保留16参数形状，不虚构空专家执行。
- checks使用独立字面route顺序和逆索引，核完整缓冲及返回记录、split转置、全部33对与有限值。verify只读当前已核身份的checks，重核已存形状/复制/差值，不调用candidate/reference/Torch或重做派发、矩阵、梯度。
- transfer中完整记录含检查metadata，不表示网络传整份Python字典；消息账另限四向向量和一次门权。真实通信0，320+40的发送口径排除接收重计与metadata。README明确区分。
- driver先排他建目录并保存共享progress，路径/行调用attempted在前；中间数组逐步挂入，失败保存不依赖函数最终返回。manifest失败也在处理范围，非有限JSON与磁盘故障保留边界准确，无故障注入。
- README不绑定生成身份，config是原设计字节。异地cwd从脚本定位合同，结果路径按传入值；不加载结果目录Python。

这仍是源码与合同审查，不是33对数值通过、后端或任意输入验证。源码/本审查私有push后由root唯一执行2F2B、1autograd、0更新；随后保存原包、一次异地cwd只读verify和独立结果审读，不增加fixture。
