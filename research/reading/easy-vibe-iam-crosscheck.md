# easy-vibe IAM 定点核查

2026-09-19，仅网页阅读，没有云账户变更、命令执行或凭证使用。

- [AWS IAM 最佳实践](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)：本次工具返回正文4–104行已读。建议人类用户通过联邦身份使用临时凭证，工作负载使用角色；MFA部分明确建议抗钓鱼的passkey/security key。长期密钥仅适合特定限制场景，更新策略依据需要，不是文中统一90天必然最佳。没有逐一读其全部链接。
- [AWS SCP 文档](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html)：本次正文5–100行已读。SCP界定权限上限，不自行授权；适用于成员账号，包括其root，管理账号与service-linked roles等有例外。不能写“root不受显式Deny”或“有Allow无Deny就一定允许”。
- [IAM请求评估顺序](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic_policy-eval-denyallow.html)：搜索工具返回了策略评估正文，读了显式拒绝、组织策略、资源主体差异与会话策略段；未检查流程图或相邻页面。这里只作限制条件核查，不把检索算作整套AWS IAM教程通读。

与上游片段直接比较：目标角色账号和get-caller-identity的预期账号不同、ExternalId条件未传参数、instance profile未自行切换目标角色、export作用域不跨后来shell，这些是片段自身的逻辑问题；没有实际连AWS复现。其他待核产品名称、统计原始报告和内嵌交互源码仍单列，未冒记完成。
