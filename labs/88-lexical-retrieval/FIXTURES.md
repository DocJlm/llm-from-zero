# Lab88实现前输入

2026-10-05，作者编写。当前先固定资料和预期，retrieval.py尚未实现。这些输入全是原创教学数据或本仓库Lab87已有离线产物，不是模型生成、用户行为或线上搜索日志。

- scenarios.jsonl：24个完整场景。每行展开全部资料、可信profiles、分析器/评分配置和带确切身份的请求，不依赖“上一例再改一个值”的隐含状态。
- analysis-inputs.jsonl：21个完整分析输入，包括数字/英文、标点边界、Unicode码点位置、短子串失配与v2最长匹配。
- invalid-inputs.jsonl：42个完整坏输入，每个附带完整有效baseline和待执行操作。孤立surrogate用合法JSON转义保存，不能把它直接写成非法UTF-8。JSON解码类案例的payload保留完整待解析字符串。
- lab87-inputs.json：绑定15个上游实际文件的字节/SHA，12个阶段/actor请求。快照全文位于同一仓库的已跟踪Lab87产物，绑定路径明确；不重新执行Lab87。
- expectations.json：独立的手工词项边界、TF/DF/长度、准确分数中的对数参数/有理TF因子、候选次序、状态与拒绝码。新执行入口不得读取本文件来构造结果。

主算式沿用已在研究探针核过的作者四文档例子，其他分数因子在实现前手写；不冒称此前从未见过任何算式结果。Lab87允许ID继承其已有candidate-pools，明确不是新手算出来的排名。新检索结果仍需要实际执行与全扫描对照。

## 身份约定

canonical JSON使用UTF-8、ensure_ascii=False、sort_keys=True、separators=(",", ":")及allow_nan=False，再取SHA-256。数组保留顺序。toy的index_id为完整snapshot的摘要；policy_id为按doc_id排序的doc_id/allow_groups数组的摘要。profiles_id为完整profiles的摘要。Lab87直接继承其index_id与policy_id。

retrieval_id来自完整lexical-view-v1描述符：上游index_id/policy_id、profiles_id、actor_id、完整analyzer/scoring、field=search_text、empty_documents=exclude_from_statistics、statistical_unit=record，以及按doc_id排序的允许候选身份。候选身份为doc_id、原记录canonical SHA和打分文字UTF-8 SHA。空词项候选仍在身份清单中，统计时才单列排除。

toy原记录就是snapshot.documents中的完整对象；Lab87原记录就是快照chunks中的完整对象，doc_id采用chunk_id。目录路径和记录的显示标题不参与打分。

## 错误与空态顺序

配置/输入替换先在副本上完成验证，成功才更换当前状态；失败保留当前身份。请求先核完整字段、类型、长度、top_k，再核当前index/policy、actor与retrieval_id。空查询不会绕过身份检查。有效身份下，N=0优先返回no_searchable_documents，其次查询词项为空返回empty_query，最后区分no_match与ok。

本地snapshot恢复属于可信固定数据的重放，不接收任意外部路径。故障绑定案例只在临时镜像里追加字节，不修改真实Lab87文件。源码、schema与所有输入绑定核过后才导入Lab87；它的candidates方法继续承担实际组过滤。

没有磁盘检索缓存，没有登录认证或文件保密边界。当前阶段只指本次教学重放所选的active快照，不能把历史S0的“当时当前”称为今日数据库状态。

独立审查尚未进行。完整合同见research/reading/application-sparse-lab-design.md；实现前freeze记录另存research。
