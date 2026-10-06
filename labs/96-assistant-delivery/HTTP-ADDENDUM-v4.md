# HTTP补充v4：从笔记读取原尝试

2026-10-06。保留原HTTP.md及原21输入，不改变写入、令牌或范围规则。

新增GET /api/notes/{id}/source，返回现有AttemptView形状。它在一个只读快照内，先核当前NoteView的owner/范围及笔记—草稿—材料绑定，再返回该草稿所属尝试的当前视图。笔记已经遮盖时拒绝；没有裸原件、任意文件、SQL或URL入口。后续原件查看仍用既有attempt/artifact所属关系和当前范围检查。

这个入口让界面更新笔记时直接定位原尝试，不逐个下载整份任务历史猜测draft_id。保存仍是原SaveRequest与revision CAS；若读取后笔记被更新，后续保存仍须冲突，不覆盖新修订。
