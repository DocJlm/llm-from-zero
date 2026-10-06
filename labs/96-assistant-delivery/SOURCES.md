# Lab96来源与采用边界

课程资料由本项目为本实验原创编写，属于教学材料，不是真实服务日志、训练记录或模型输出；许可沿用本项目CC BY-NC-SA 4.0。course_path为现有课程的逻辑路径，仅作关联，资料不是那些页面的逐字摘录。完整许可证及依赖许可将在发行包内保留，不能只靠本文件链接。

检索约定参考本项目Lab88 retrieval.py：研究阶段读取1–378行，其中分词137–159和评分366–378完整。现按冻结词表/分词与BM25公式在src/llm_study_assistant/retrieval.py实现，不动态导入旧Lab或它的保存榜单；初始化、导入、分段、任务及状态均另实现。旧文件SHA在研究接收记录中固定。Lab91的旧请求校验、Lab94双库工具协议和Lab95有限工具不能直接删校验改名成本应用。

安装、资源与固定vLLM接口的一手原文、实际范围及身份见仓库根research/reading/application-delivery-runtime-ledger.json；具体合同见runtime-contract.md。Python/SQLite持久化沿用application-task-state-storage-ledger/notes的已读范围及实际旧探针，不将旧探针算本实验执行；新增进程监督/互斥仍需具体接续核对。

Datawhale hello-agents第13/16章及配套材料实际复读记录在application-delivery-datawhale-ledger/notes。只采用其具体分层讲解与交付观察，没有复制旅行规划/代码审查产品、源码、图片、上游品牌或主题目录。

网站继续使用easy-vibe衍生VitePress/Vue架构，具体已有复用来源及修改说明见根THIRD_PARTY_NOTICES.md；独立包采用的组件和样式须在实现时逐项登记，不宣称当前空目录已有UI。

模型权重不随应用包分发，不自动下载。固定Qwen3原模型与vLLM/Transformers各自许可和输入身份分别记录在模型实验设计；本轮没有下载或运行模型。

网络补充范围见research/reading/application-delivery-system-source-ledger.json：Python3.13 http.client正文全文、本地3.13.7四个完整方法，PyTorch官方cu128仅两个wheel链接/SHA，已有进程/启动器笔记及vLLM元数据限定回读。图表、链接目标和安装/ABI不因此算已读或已验。完整输入冻结在input-freeze.json；本来源说明允许随真实实现继续补采用路径，不替代冻结规范。

本次新增Python模块采用标准库与已研究的jsonschema4.26.0，源运行检查确实使用Python3.13.7/SQLite3.50.4；这些是维护验证范围，不是模型实验。没有复制外部UI组件，尚未构建分发包。输入冻结与原许可证仍保留；发行许可与Vue来源登记尚待实际采用后完成。实际首次失败、修复及检查见IMPLEMENTATION.md。

后续网络模块采用前述已读Python http.client/read1和Windows直接解释器/launcher约定，使用标准库socket/subprocess/有界队列，不新增云服务或执行上游vLLM程序。NETWORK冻结合同、wire Schema与作者raw HTTP原件是实现/检查依据，案例期望留在包外。N29测试时限修订独立保存于input-amendment-v2.json；原失败和v1输入保留。实际运行使用本地协议替身，不能作为真实模型/分词器或外部API质量来源。


状态检查采用Microsoft三个进程API与权限表的限定小节，范围/观察/快照见research/reading/application-delivery-state-api-ledger.json及state-api-acquisition.json；HTML归档不另计全文阅读，也不算新Datawhale阅读。只读等待句柄没有TerminateProcess权限，实际父子退出与数据库字节证据另在state结果，不能用文档代替运行检查。

容量补充v3来自本项目B01–B03实际失败，新增runtime-extension-limits及Schema为原创合同数据，身份/采用边界见CONTRACT-ADDENDUM-v3.md和input-amendment-v3.json；原素材/依赖许可不改变。当前检查与剩余交付门槛见STATE-AND-LIMITS.md。
