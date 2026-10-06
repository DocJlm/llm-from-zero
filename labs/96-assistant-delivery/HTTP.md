# Lab96本地HTTP入口（设计，未实现）

与CLI共用同一运行层、数据库和Schema。仅监听127.0.0.1，默认8765，端口可由可信启动参数更改。model服务端口另由vLLM profile指定，不能从网页问答传入。

## 本地请求边界

启动时生成至少32字节随机能力令牌，令牌只写到当前工作目录权限受限的连接文件，并在本地CLI展示连接方式；不进入URL、常规日志、资料包、数据库事件或模型输入。网页提供粘贴令牌的连接区，只保留内存，不写localStorage。连接文件在正常退出时清除；重启换令牌，旧令牌失效。它是本地能力，不是多用户登录系统。

所有/api请求须Authorization: Bearer令牌（常量时间比较）；Host必须精确为127.0.0.1:实际端口。带Origin时必须精确等于本服务http origin；Origin:null拒绝。无Origin仅给带有效令牌的本地CLI客户端使用。无跨域CORS头；不以IP来自loopback替代令牌核验。

仅接Content-Type application/json、有限且合法的单一Content-Length；拒Transfer-Encoding、不读超额body，不对重定向继续发送令牌。限制路由、方法和ID语法；不提供任意文件、URL或SQL入口。前台body<=262144 B，嵌入文本仍受各Schema约束。静态文件只映射发行清单，拒路径穿越、未知文件和目录列表。

页面把资料、原答、异常作为文本呈现，不执行来源HTML。API、HTML以及含用户内容的响应不缓存；敏感诊断不返回原始配置或密钥。完整服务原答只通过受当前scope检查的单个attempt详情返回，不提供绕过检查的裸下载路由。

## 路由

| 路由 | 方法与作用 | 形状/副作用 |
|---|---|---|
| / | GET静态入口 | 无会话内容；不包含令牌 |
| /assets/... | GET已声明资产 | 固定资源名映射 |
| /api/status | GET运行版本/能力/繁忙状态 | 令牌后返回；不检测模型生成 |
| /api/tasks | GET列当前owner任务；POST创建任务 | TaskCreate→Task；创建有operation_id |
| /api/tasks/{id} | GET任务信息 | 当前owner检查 |
| /api/asks | POST接受新问题 | AskRequest；extract/generate，replay_fixture在网页拒绝；202含AttemptRef |
| /api/attempts/{id} | GET历史或运行中详情 | 当前scope过滤，含事件游标和Draft/Check；只读 |
| /api/attempts/{id}/cancel | POST取消一个本地活动尝试 | operation_id；不声称远端已取消 |
| /api/attempts/{id}/recompute | POST创建新attempt | 新request_id；仅extract；源query/参数保留且材料重取当前版本 |
| /api/notes | GET当前owner可见笔记；POST保存 | SaveRequest→Receipt；提交后提示 |
| /api/notes/{id} | GET当前可见笔记 | 同时显示候选/读者注释/审核范围 |
| /api/operations/{id} | GET查询原操作回执 | 只读；当前owner/scope检查，不触发重写 |
| /api/reviews | POST保存人工语义审核 | ReviewRequest→Review，独立operation_id |

配置、权限和资料导入用可信本地CLI；HTTP不接任意本地路径。CLI读历史可用数据库只读连接；服务持写锁时CLI写入报告workspace_busy，不能绕开互斥。

错误对象为ApiError，含error_code、可阅读message、correlation_id、retryable=false；不使用一个success布尔值合并所有阶段。HTTP400格式/Schema，401令牌，403范围，404不可见或不存在，409ID/修订/忙冲突，413体积，503就绪失败。已接受的attempt后续生成失败仍通过其状态读取，不能把查询详情返回200当生成成功。

以上路由和前台体验仍需实际实现与浏览器核查。表格不是已运行的端点清单。
