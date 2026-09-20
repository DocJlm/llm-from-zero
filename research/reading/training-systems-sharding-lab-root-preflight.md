# Lab73首次执行前：root接收

2026-09-21。root全文读7份Lab文件（5源码、config、README）、作者检查与交接；前一批已完整接收冻结设计/来源笔记并完成独立纸面设计复核。此次另做5源码AST解析通过，未import Lab、未运行CLI/fixture、无sqrt/状态更新/逻辑集合执行。作者既负责研究又负责实现，作者检查与独立代码审查分别留存。

## 静态判断与唯一修订

候选按owner/参数寻址、从RS输出取梯度并只更新有效坐标；参照直接canonical 0–12求梯度/Adam，不共用关键地址和更新helper。检查另有字面量坐标地址oracle，并从实际owner状态读取39个p/m/v值，配13梯度作52对比较。padding无moment、不更新；E两个使用位置检查真实is；给定38贡献不伪称模型反向。

状态模拟时点保留root、释放并再AG child、RS输入输出同时存在、child梯度等root完成才更新。载荷按活跃ID集合计槽，排除Python/allocator/日志/输入/参照/真实通信暂存，不把352/304预期当实测显存。checkpoint写读各一次，读回重建新对象及共享别名，不再更新，故不证明继续训练轨迹。

异常捕获保留共享sink中间行与attempted/completed；最终manifest最后落盘，report写complete本身不足够。只读verify不导入机制或Torch，也不从结果路径选择源码执行；按当前生成源和冻结合同、保存字节/记录结构核验，不宣称独立重算数学或防篡改认证。

root与独立审查者共同发现README维护问题：作者最初将README纳入必须当前完全一致的生成源，更新运行说明会使原包verify失效。唯一源码修订在protocol.py：剔除README，增加说明注释；仍绑定5个Python文件、config和3份冻结合同。修后protocol6119B SHA `bd154ab1573c66b2b4688e11c221d9a1eb4e257340fd36f1ffbe8c974741d9db`，其余生成源/输入/数学/调度不变。作者记录保留旧protocol身份，独立记录另闭环新版，不能改历史来冒称作者原版。

## 后续一次范围

源码与独立审查先私有push后，root仅运行一次固定fixture到新的 `labs/73-sharded-training-state/results/reference-v1`；正常预算3AG/2mean-RS、参照13+候选13坐标更新、26sqrt、52数值对、checkpoint1写1读、8组检查。无神经网络F/B、随机、Torch、通信、benchmark、另一次恢复后更新。失败保留原包并按实际成本记录，不静默重跑。

若成功，在另一cwd用脚本/结果绝对路径执行一次只读verify，0新增机制；随后读取已保存关系作独立结果审读。实现为标准库CPU模拟，不为本章安装环境或租用GPU。正文与README完成结果说明后再私有push；网站验收另行进行。

目前仍为执行前记录：不预填成功、数值误差或保存恢复成绩。
