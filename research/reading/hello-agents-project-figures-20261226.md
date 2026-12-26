# 表格出现两次，平均数该怎么算

2026-12-26。继续看 Datawhale [DatabaseAgent 示例](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Co-creation-projects/939147533-DatabaseAgent/README.md#L88-L92)。一张图中，工具回传的整表下方又出现一份回答里的表格。下一组截图问其中一个部门的平均值。直接数屏幕里所有可见的行，已经把工具返回和回答展示混在了一起。

## 从一次性输入复算

我先在[建表文件第 7 至 11 行](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Co-creation-projects/939147533-DatabaseAgent/setup_database.sql#L7-L11)核对列的顺序，确认部门在第三列、所求的数在第四列。然后只取[第 45 至 54 行](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Co-creation-projects/939147533-DatabaseAgent/setup_database.sql#L45-L54)的示例行。十个主键互不相同，按问题指定的部门筛完剩四行。合计 59,000，除以 4 得 14,750，和图里的单格结果相同。

重复整张表恰好会把总数和行数一起翻倍，让错误做法也算出同一个平均数。若重复的只有前半张表，结果就未必相同。所以除了看最终数字，还要保留**按哪份输入、选了多少个不同的记录**。本次仅从文本读取字段，没有连接数据库或执行上游查询。未抄录姓名、联系方式及终端输出。

## 空白文件还是图形集合

另一处例子是项目里的 [icons.svg](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Co-creation-projects/aatanxiao12-beep-YingQian/frontend/public/icons.svg)。把它作为独立图片打开时显示空白。阅读定义后找到六个带标识的图形。随后在禁用外部请求的本地空白页中按原标识分别引用，看到六种图案。只记“打开过文件”，会漏掉它在被引用时才显示的内容。

[HelloClaw 项目](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/Co-creation-projects/tino-chen-HelloClaw/README.md#L6)的三个 SVG 文件位置则共用一份底图。图标之间按固定 Git 文件标识和长度对应，读代表图，不重复计算内容。另有一份 ICO 在浏览器里显示成双色 V 形，单独登记。聊天截图能观察到同一会话里称呼的变化，未验证重启后的读取。

## 位置、内容和出处分别计数

[本轮逐图记录](hello-agents-project-figures-20261226.jsonl)复核 44 个位置，按字节对应 42 份内容，含 32 份 PNG、4 份 JPEG、5 份 SVG 和 1 份 ICO。九份项目说明对回 23 处引用。另有 21 个位置未在原表登记直接引用，覆盖 19 份不同内容，按独立图形或画面观察。读图侧重可见结构、示例过程与结果，未逐字核长拼图、窗口外文字或遮盖内容，没有使用图中的医疗或投资建议，也未运行截图中的命令。

[检查程序](hello-agents-project-figures-20261226.py)从仓库外的固定资料读图片和说明，建表文件来自项目的 .references 缓存。沿用[上轮图像复核的渲染环境](hello-agents-context-20261226.md)，另用同一 Playwright CLI 入口作为本表程序的唯一参数生成一次符号预览。已有两套预览时运行 `python -B -X utf8 research/reading/hello-agents-project-figures-20261226.py` 即可复核。[结果清单](../manifests/hello-agents-project-figures-20261226.json)连续两次一致。来源 [README](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/README.md)标 CC BY-NC-SA 4.0，未据此推定画面内所有标志和素材的单独权利，原图均留在仓库外。

这 44 个位置已经登记过。保留既有正文状态，未把界面截图当作实际使用产品的记录。

统计范围见[六批复查与原 79 表的逐行对照](systems-media-repeat-20261226.md)。本批清单的 progress 从原第 68 表起算，只用于还原复查过程。
