# GLM-V v6全文、固定发布物与Lab130制作记录

2026-10-22，父提交 `c9a96e7d76666bb5621fa288385264e53cc6fa2a`。当前Goal active，私有持续备份；本批是研究、两份候选稿与原创CPU实验，不是全书或网站验收。目录仍180课程/23模型/35带读/40实验/1资源=279内容，加7导航共286。

## 实际阅读与版本

- [论文2507.01006v6](https://arxiv.org/abs/2507.01006v6)，42页全部印刷文字（含74条参考、作者表和附录打印的代码片段）通读；23页PNG逐张实看，覆盖全部20幅编号图和3张表。图内省略号不是已读的剩余代码；图8—10三帧视频案例没有源视频播放；图17的42份文档缩略图不是底层报告全文。图20两次裁剪只看打印图与参数，没有执行工具。
- [GitHub GLM-V](https://github.com/zai-org/GLM-V/tree/933a49c79979de86cb09bf558d9beb1f10e35b76)固定 `933a49c79979de86cb09bf558d9beb1f10e35b76`（2026-10-17）。根README、LICENSE、requirements及6份奖励配套完整文字/代码阅读；不是全仓通读。
- HF五型号分别固定4.1V Thinking `3c1471e51dc811b589d4d12b1c1c7c1c941267c2`、Base `5e8d1942554a9277eabcf9e83211bbf9c86136ee`、4.5V `ed47433b37111465ec527affaaddceff371bca04`、4.6V `4e2d47eb0b41c5280d8294b17cef9e94fdcfff46`、4.6V-Flash `411bb4d77144a3f03accbf4b780f5acb8b7cde4e`。每份config/preprocessor/generation/template/tokenizer config/README均有实际范围；大型tokenizer payload、权重和框架实现未下载或运行。

47条文件记录：**28完整文字、3份已读锚点加完整diff、8字节重复映射、8选择元数据**；PDF另列42页，不重复当47条之一。tokenizer JSON用无损紧凑打印读全部值，3份diff覆盖完整文件差异。下载共48个HTTP200源对象，获取时not_read保留为历史状态，实际读态以[文件台账](glmv-primary-files-v1.jsonl)、[逐页台账](glmv-v6-pages.jsonl)和[视觉记录](../glmv-primary-v1/visual-reading.json)为准。相同SHA不重复记新全文信用。

第一次试图整批打印HF配置超过上下文而被截断，没有给那些未显示内容阅读信用；随后按小批完整阅读。一次LICENSE与维护文件合并打印被截断，LICENSE全部显示，受截断的旧制作记录不作为新全文。Web PDF工具因40.8MB大小上限拒绝，本地普通HTTP下载成功200；它不是源站禁止访问。p1渲染保留Symbol/ArialUnicode两条字体警告，图文实际可读。

[旧Datawhale对账](../glmv-primary-v1/prior-reading-reconciliation.json)仅核3篇4.1V教程原台账及SHA：2026-09-19、self-llm `e0fe14a35123f5cab6d32cb9e716b571bf0994cf`。原正文/代码/保存输出范围保留，图片与远程实现不升级已读，本批新增全文信用0。coverage/media索引不重复算阅读。旧文章中的下载错模型、换行命令、停止/切片、无实际Trainer调用与文本微调非视觉改善等疑点沿原记录，不开展无关产品全面审计。

## 教学观察与技术结论

1. 4.1V/4.6V-Flash小路线与4.5V/4.6V Air路线分开；AIMv2初始化、MLP、3D卷积时间2、2D-RoPE/插值绝对位置/语言3D位置/字符串时间戳分层讲。图2token数不能跳过resize/整数grid当显存公式。图3仅MathVista非选择题pass@k，无数字化曲线伪精度。
2. 初始图文/书池、OCR图片、定位/GUI标注、指令数据各有单位。三阶段长度×batch×步数仅槽位上限，EP/PP/CP不反推出总GPU数。loss-free路由仍有小序列平衡项。
3. RLCS离线难度与在线重采样、扩采样分别解释。报告对倍率作EMA；系数、init、cap、invalid=1、实际不满批处理未完整公开。本书实验选择全部显式标记。p14样本归约经验与文本GLM4.5的token归约经验不合并成普遍结论。
4. OCR源码要求起始think和唯一box，空格规范化、阈值与可选LLM后备改变实际奖励。双空字符串路径可能除零；上层是否屏蔽未知，是静态疑点而非一次已执行崩溃。工具文本的box文档“每对”与实际只取外层不同，LaTex合法box优先，混用标记时不能简单说所有box都计入。上游测试文件只读未跑。
5. p15表2手工两列42行后精确比较：4.1V严格胜Qwen72B **28**、平0，正文称29未解释。OCR Kimi86.9高于加粗86.5；表2/3 RefCOCO85.3/87.4、LV44/45.1不同。无从把这些版本强行合并。[算术记录](../glmv-primary-v1/paper-arithmetic-v1.json)保存值与口径，不是新评测。
6. 图6全部25格转录核算，混合超过所有单域仅3/5列；Grounding/GUI未超过最强单域，不代表相对SFT没增益。单域数据量对应混合中的该域份额，不是等总计算。列内颜色归一化不能跨列比较。
7. 评测成功请求≥95%，失败被排除；条件分数须伴覆盖率。Design2Code附录用o4-mini视觉评分≥80的比例，非像素一致/功能测试。案例中的化学推理、城堡地点、人物关系、报告行业结论不因出现在模型答案里就作为本书事实采用。
8. HF配置：4.1V image151343→后续151363；think/answer/box有独立added ID不等于special真；Base answer开头标志和Thinking不同。后续image/video decoder假但additional_special_tokens列有，实际加载行为待运行核。音频token条目不证明这些模型已支持音频输入。
9. 4.5 tokenizer128000与config65536、4.6 tokenizer128000与config131072须记录差别。4.6V-Flash generation与旧4.1V字节相同，EOS151348在当前tokenizer已是code_middle，而text_config EOS没有该ID；只确认文件不一致，未声称运行必失败。
10. 4.5/4.6模板都含工具调用；4.6新增工具返回媒体列表处理不等于占位符自身含像素。旧思考清理只针对最后user之前。4.1模板没有tool分支或thinking开关。当前requirements5.13.0与根README v0.5.13+矛盾、HF卡更早版本下界，不能拿最新仓库当论文环境锁。
11. 4.5卡finetune JSON字符串含原始换行；模板条款与数据中保留think需分训练/历史/当前轮解释。Base卡大段Thinking成绩不能给Base。4.6卡16K输出推荐与论文8192分开。示例的全盘媒体目录、外网监听和SDK入口不直接复制成读者运行指令。
12. Repo LICENSE是Apache-2.0（2026 Z.AI），五HF卡license字段MIT，论文CC-BY4.0。五模型清单无独立LICENSE，本批记录absent未请求404。三类资产分别记录；本书不复制上游代码或媒体。

## 制作与实际检查

[模型稿](../glmv-primary-v1/model-candidate.md)与[论文稿](../glmv-primary-v1/paper-candidate.md)各8节6个展开答案，论文4公式；互链主线与[Lab130](../../labs/130-glmv-curriculum-sampling/README.md)。候选稿没有加入正式站点计数。

Lab130纯标准库Fraction程序：20个p/K组合、1390个二元结果穷举；概率质量/优势/解析式相等；二项尾部、95%最小预算、6轮EMA含q=0、4领域筛样比例、评测覆盖与DP分母均作精确核对。目标8、q7/8，10尝试满足概率.8804978467524052，11尝试.9610311863943934。无随机模拟、模型采样或训练。

完整视觉RL设计含512张拟制合成图及384/64/64分割、3臂×3种子、24调度轮/128尝试组上限/K4、恢复/全局分母/CPU到多GPU验收。最大主训练110592生成序列，开发6912、测试2304，合119808/61341696最大新token；10条加载探测等额外开销另列。图像数据、GPU训练器和模型实验尚未实现，不伪造可执行命令、性能或费用。

所有0边界：模型前向/反向/训练/分词/rollout/GPU/收费/新依赖/新代理均0；已获用户确认的B音频完整听核沿用。本批不启动站点/浏览器，不重复全站测试；当前没有前端变更。具体脚本、实际命令/退出码与检查范围见[本批验收记录](../glmv-primary-acceptance-v1.json)。

## 尚未读取或完成

根README3图、五HF卡外链媒体、奖励README logo、全部GUI/demo/其他verifier及Transformers处理器/模型完整源码未读；4.6博客与现代5.x报告仍待接续。论文图内视频没有播放，财报原件没有打开，工具没有执行。下一批先做GLM-V三正式页/交互/实验包及网页有界验收，并按采用需要核processing细节；然后继续其他现代GLM与所有剩余家族、多模态、Datawhale/Notebook/练习/媒体及整书总验收。仓库仍私有，Goal不能complete。
