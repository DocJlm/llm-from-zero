# Lab93输入来源与冻结前状态

当前文件由research/author-application-agent-control-inputs.py在controller.py不存在时编写。它只生成输入和作者预期，没有执行循环、工具、模型或分词器。

- 67个作者场景、149个完整原始响应事件；raw/Sxx/dxx.txt不做JSON修补。
- 3个固定代码工作流的8份预期提议；raw/Wxx是golden，不作为运行时动作来源。
- 70份逐run终态/核心计数/步骤预期，24份绑定原始final字节的作者语义判读。
- 20个明确非法输入变更；6个模型run的CPU/单GPU/多GPU实验设计，未执行。
- 资料源是Lab90已存在的原创toy记录，T01的8次不是本批新训练实测。Datawhale/论文原件不在本Lab，也不上Git。

制作过程中845eb1先生成64场景/143事件，434964仅追加S65–S67（teacher正向权限、不存在记录、游标未知返回）。02a656发现追加导致两个文件列表顺序不同，42fcab核每ID内容一致后统一次序。d7c6f9为第一版输入冻结，随后作者复核把未来模型实跑时间profile与离线5000ms逻辑夹具分开；所有67+3轨迹/预期原字节均不因此改变，旧freeze原件保留在research/manifests/application-agent-control-lab-freeze-20261006-v1.json。这些是**实现前的输入修订**，不是运行失败后修改gold。当前冻结以research/application-agent-control-lab-freeze.json为准。

精确行为与尚未发生的执行边界见CONTRACT.md。后续实现不得读取expectations/manual-reviews/workflow-golden来作动作选择或决定通过，不得把这些作者案例的通过比例称为模型Agent准确率。
