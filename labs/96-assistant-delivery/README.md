# Lab96：交付一个能排错的课程学习助手

这是1514配套实验的制作目录。input-freeze.json锁定147份规范/Schema/资料/案例/模型设计文件，六组共120项作者案例，另有32个模型profile-case计划。现已实现**开发阶段的共用运行层、源码CLI、固定本地vLLM通信、恢复与分层容量控制**。当前采用输入的核心29/子进程12/网络38/状态12共91项通过，另17项补充检查通过。N29测试时限按v2修订，完整摘录/首帧容量按v3补充；旧输入和真实失败保留。实际模型调用0。HTTP/Vue、安装发行包和独立复核仍待，不能把协议替身通过当作真实模型或完整产品验收。

完成后，读者应能安装独立发行包，通过CLI或本地Vue页面提出新的课程问题，查看真实检索原文、请求阶段和生成/核查状态，保存笔记，再重新打开查看同一任务。默认原文摘录不需要模型、API密钥或GPU。明确选择本地模型生成时，才使用已配置的固定接口；固定响应重放用于教学回归，始终标明来源。

- 合同与行为：CONTRACT.md、HTTP.md、PERSISTENCE.md。
- 将随安装包提供的Schema、原创课程资料和算法参数：src/llm_study_assistant/schemas与data。
- 作者回归输入：fixtures；不能被普通运行层读取以查表回答。
- 来源与改造说明：SOURCES.md。上游快照不随包分发。
- 进度及尚缺项：research/application-delivery-progress.md（仓库根下）。

源码运行方式见IMPLEMENTATION.md，最新状态/容量检查见STATE-AND-LIMITS.md。冻结合同的“设计/未实现”文字是当时状态，147原文件未改。修订身份见input-amendment-v2.json和input-amendment-v3.json；当前剩frontend21/product8共29项。原N29和修复前的容量失败没有改标为通过。
