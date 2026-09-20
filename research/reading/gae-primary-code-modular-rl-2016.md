# GAE 作者公开实现：固定版本的必要源码阅读

记录日期：2026-09-20。状态：**作者来源与完整提交已固定；7 个必要文件完成下表所列阅读；未运行上游。**

本文研究对象是 **John Schulman 公开的后续 TRPO-GAE 实现**，不能确认它对应 GAE 原论文训练代码。这里的“后续”相对于 2015 年论文初稿；固定提交是 2016 年，不能把它当作 2018 年论文 v6 的配套复现实验。

## 1. 身份与固定入口

作者自己的 [TRPO-GAE (Version 0) writeup](https://gist.github.com/joschu/e42a050b1eb5cfbb1fdc667c3450467a) 明确给出仓库 `joschu/modular_rl` 和完整提交 **`50cdfdf375e69d86e3db6eb2ad0218ea6aebf371`**，而不是由第三方示范代码反推作者身份。本次保存该说明文件的固定 Gist 修订 **`db87deed55ef0eff268b09218c3ce03e16be5ace`**。官方 [commit patch](https://github.com/joschu/modular_rl/commit/50cdfdf375e69d86e3db6eb2ad0218ea6aebf371.patch) 标注提交者 John Schulman、时间 2016-04-27 00:36:30 −0700。

固定版本的 [README](https://github.com/joschu/modular_rl/blob/50cdfdf375e69d86e3db6eb2ad0218ea6aebf371/README.md) 说明其 TRPO/PPO 使用神经网络价值函数与 GAE，并引用 arXiv:1506.02438。作者 writeup 列出自己的实验参数，包括 $\gamma=0.995$、$\lambda=0.97$、两层 64 单元 tanh 网络。这些是作者此处公开实验的配置，不据此填补原论文中的实现细节。

主代理另行完成论文 v6 的 14 页阅读，并回传：正文和参考文献没有给出代码仓库，只有视频项目 `https://sites.google.com/site/gaepapersupp/`。本子任务没有把这一回传当作自己的论文通读记录。本次直接请求视频项目地址，只得到 Google 登录页；该响应与提取文本已保存并标为“非补充材料正文”，不计为补充内容已读。作者主页访问超时，GitHub API 请求遇到 403 限流；改用官方 codeload 的固定提交归档与 commit patch 完成定位。无需第三方镜像或另一套后续官方实现。

## 2. 实际阅读范围

以下路径均属于同一个固定提交。`rg` 定位只是检索，正式阅读范围以实际展开阅读的行号为准。整个归档有 28 个文件；只提取下列 7 个，不把其余 21 个归档文件标成已读。

| 文件 | 总行数 | 实际正文阅读 | 具体观察 |
|---|---:|---|---|
| `README.md` | 37 | 全文 | 确认 GAE 论文引用、作者库定位及当时 Keras/Theano 依赖；没有声明是原论文原训练代码。 |
| `run_pg.py` | 67 | 全文 | 根据 `env.spec` 解析局部轨迹长度，构造 agent，进入策略梯度主循环；没有执行启动或清理输出目录的代码。 |
| `modular_rl/core.py` | 562 | 1–185、393–440、494–522 | 读采样、GAE、价值拟合和优化器调用；第 185 行只到策略类的开头，其余策略/分布类不作完整阅读声明。 |
| `modular_rl/trpo.py` | 155 | 1–107 | 读到 stored advantage 进入 TRPO surrogate 的调用；107 行之后的线搜索与 CG 不在本次审读范围。 |
| `modular_rl/agentzoo.py` | 139 | 1–50、72–121 | 确认 `TrpoAgent` 绑定 updater 与 baseline、价值输入含时间特征、`mixfrac=0.1`。确定性网络构造主体及末尾 PPO agents 未读。 |
| `modular_rl/misc_utils.py` | 201 | 1–27 | 完整读 `discount` 的有限反向折扣和实现，未读其他工具函数主体。 |
| `modular_rl/filtered_env.py` | 27 | 全文 | 此包装器原样传递 `done`；在本次读到的 `run_pg.py` 路径中没有实例化它，不能用它代替未检查的 Gym wrapper。 |

另外完整读了固定 Gist 的作者说明文字；commit patch 仅用头部核身份与日期，不把其中展示的 CEM 命令当作已审计实验。

## 3. 调用顺序与 GAE 的精确计算范围

调用链为 `run_pg.py:60` → `core.py:75` 的主循环 → `get_paths` → `do_rollouts_serial` → `rollout`。每轮先收集 paths，再在 `core.py:89` 用当前旧价值函数算优势，接着拟合价值函数（91 行），最后更新策略（93 行）。因此价值拟合发生在策略更新之前，但策略更新用的是拟合前已经存入 path 的优势，不会自动用新价值函数重算优势。

设一条保存下来的片段含 $T$ 个动作，$b_t$ 是旧价值函数对第 $t$ 个已保存动作前观察的预测。`compute_advantage` 在 [core.py:49–62](https://github.com/joschu/modular_rl/blob/50cdfdf375e69d86e3db6eb2ad0218ea6aebf371/modular_rl/core.py#L49-L62) 实际计算有限长度的

$$
\delta_t=r_t+\gamma b_{t+1}-b_t,\qquad
\hat A_t=\sum_{l=0}^{T-1-t}(\gamma\lambda)^l\delta_{t+l}.
$$

其中末尾额外补的 $b_T$ 不是统一从下一观察推理得到，而是以下实现分支：

$$
b_T=\begin{cases}
0,&\text{path 的 terminated 标记为真},\\
b_{T-1},&\text{标记为假}.
\end{cases}
$$

折扣和来自 [misc_utils.py:9–27](https://github.com/joschu/modular_rl/blob/50cdfdf375e69d86e3db6eb2ad0218ea6aebf371/modular_rl/misc_utils.py#L9-L27)：反转序列后调用线性滤波器，再反转回来。这里是片段内部的有限累加，不会越过 path 边界把下一次 `reset` 的数据串进来。

随后将同批所有 path 的原始优势合并，减均值并除以该批标准差，再覆盖各 path 的 advantage。也就是说 [trpo.py:68–79](https://github.com/joschu/modular_rl/blob/50cdfdf375e69d86e3db6eb2ad0218ea6aebf371/modular_rl/trpo.py#L68-L79) 消费的是标准化后的优势。这个标准化分支没有标准差为 0 的保护；这是静态可见的边界，本次没有运行构造样本验证，也不扩展成该旧仓库的全面缺陷审计。

## 4. 终止与截断：这个版本没有现代的两种结束标记

[core.py:110–148](https://github.com/joschu/modular_rl/blob/50cdfdf375e69d86e3db6eb2ad0218ea6aebf371/modular_rl/core.py#L110-L148) 中，每条 rollout 先 reset。每次把**动作前**观察写进数组，随后执行 `env.step`。如果它返回 `done=True`，代码将 `terminated=True` 并退出；否则局部循环达到 `timestep_limit` 后自然退出，标记仍为假。最后一次 step 返回的下一观察没有再写成额外终点观察，也没有单独存入 path。

因此，只有在“局部循环结束但 `done` 仍为假”的分支，这个实现会以最后一个已保存观察的旧预测 $b_{T-1}$ 充当尾值。它不是通常写作 $V(s_T)$ 的末状态 bootstrap；两者不能在讲解中悄悄替换。若 `done` 恰好在局部长度上限处为真，代码仍走补 0 的分支。

这里直接采用旧 Gym 的单个 `done`。本次没有读相应 Gym 环境和所有 wrapper，不能断言它只代表真实 MDP 终止，也不能断言当时任何 time limit 都保留 bootstrap。需要正文讲清的教学差别是：**片段切断与真实终止不是同一件事；但这个固定版本对两者的识别能力受它实际收到的标记限制。**

批量采样阈值也不是片段中断条件。`do_rollouts_serial` 完整收完一条 path 后才累加步数，并在累计值**严格大于** `timesteps_per_batch` 时结束本批。所以它可以超过请求步数，恰好等于阈值时还会再采一条 path；不能把该参数描述为精确固定长度的跨 episode 缓冲区。

## 5. 价值目标没有直接复用 GAE

在同一个 `compute_advantage` 内，path 的 return 先由有限片段内奖励独立得到：

$$
R_t=\sum_{l=0}^{T-1-t}\gamma^l r_{t+l}.
$$

这条计算没有加末尾价值。若片段不是完整 episode，准确叫法是“没有尾值的片段内折扣 reward-to-go”，不能直接当作观察到了完整未来的 Monte Carlo 回报。它也不是 $\hat A^{GAE}_t+V(s_t)$。优势中出现的尾值不会自动进入这条价值目标分支。

[NnVf.fit（core.py:428–440）](https://github.com/joschu/modular_rl/blob/50cdfdf375e69d86e3db6eb2ad0218ea6aebf371/modular_rl/core.py#L428-L440) 把该 return 当作输入目标；[agentzoo.py:44–49](https://github.com/joschu/modular_rl/blob/50cdfdf375e69d86e3db6eb2ad0218ea6aebf371/modular_rl/agentzoo.py#L44-L49) 又指定 `mixfrac=0.1`。因而实际送入回归优化器的目标为

$$
y_t=0.1R_t+0.9V_{\mathrm{old}}(s_t),
$$

价值模型的输入还拼接了“该片段内步号 / timestep_limit”，这里的 $V(s_t)$ 只是简写，并非声称实现只用了原始物理状态。旧预测在这次拟合开始时求取。回归损失是均方误差加参数 L2 项，并经 L-BFGS 更新（[core.py:393–425](https://github.com/joschu/modular_rl/blob/50cdfdf375e69d86e3db6eb2ad0218ea6aebf371/modular_rl/core.py#L393-L425)、494–522）。这不证明原论文 critic 使用同样的拟合或正则方案。

GAE 消费 path 的 `reward` 字段。被读到的 rollout 在调用 agent 的奖励过滤器前先保存 `env.step` 返回的奖励；不能只因默认配置开启过滤器，就声称 GAE 使用了过滤后的奖励。环境自身是否已经改写奖励不在本次源码范围内。

参数还应区分“函数默认值”与“作者实验配置”：`PG_OPTIONS` 默认 $\gamma=0.99,\lambda=1.0$，作者 Gist 描述的配置是 $0.995,0.97$。本任务没有运行这些参数，也没有验证任何学习曲线或原文实验表现。

## 6. 可用于正文的结论与保留的未知

可直接使用的说明是：“GAE 用一串 TD 残差计算策略的优势估计；critic 要拟合什么目标、轨迹在哪切断、尾值如何取得，仍是实现必须交代的选择。作者公开的一个 2016 年 TRPO-GAE 版本分别计算优势与价值回归目标，不能据此把所有 GAE 实现都写成同一种 critic target。”

必须保留的未知：原论文实验代码仓库与版本未确认；这个 2016 年公开提交与论文各图、机器人和终止语义的对应关系未确认；Gym 下层的真正终止/时间限制解释未审读。本次没有安装依赖、导入上游模块、启动脚本、复现训练或改变任何上游文件。论文公式、实验数字和原文图例的核对由主代理的论文阅读记录承担。

## 7. 快照、校验与许可边界

快照位于 `.references/gae-primary/code/`，上游快照不提交。完整文件清单与逐文件 SHA-256 在 `research/manifests/gae-primary-code-snapshot-2026-09-20.json`；其中分别标记全文阅读、范围阅读和仅归档未读。固定归档没有 LICENSE/COPYING 文件；不把当前仓库页面所示许可追溯成这个旧提交已包含的许可。

- 归档 SHA-256：`A7F3CBF86E844398669F0E722E93E08635CA41A1FEA539633903C126C51E83F3`。
- 清单 SHA-256：`8487DA46F72721316FCF17007E6FE0F297960534ED6F5995E16C2F2D12F00A50`。
- 清单生成器：`research/gae-primary-code-manifest.py`，只读本地快照、计算哈希与清单，要求显式 `--output` 并拒绝覆盖；它不是 GAE 算法运行脚本。
- 实际执行命令：`python research/gae-primary-code-manifest.py --output research/manifests/gae-primary-code-snapshot-2026-09-20.json`；退出码 0，7 个提取文件与官方归档的字节一致性断言全部通过。

未修改 docs、labs、旧冻结记录或 Git。此记录与清单生成器的最终 SHA-256 在交接消息中给出。
