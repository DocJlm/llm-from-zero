# 重新打开刚保存的笔记时，两个按钮去了哪里

2026-12-30。修订 [Lab114 安装后的第一道自查](../../docs/zh-cn/labs/multimodal-evidence-assistant.md)。原文说读取失败后按钮也能恢复。这遗漏了连接失效的情形。`busy` 复位与保存回执所在的界面仍然可见是两个条件。

## 同一个点击，两种结果

从作者提交 `a13e7379350b8a92729d393fad7025615faeb953` 的 ZIP 读取 dev2 扩展 wheel，取其原有 HTML、CSS、图标和脚本，四份文件均按原字节应答。脚本与[前次重建](browser-notices-20261230.json)对应。用独立浏览器上下文输入自造任务，每次由本地测试程序返回修订 1 的保存回执。点击“重新打开这份笔记”，等待正文请求到达再暂停应答。修订历史请求正常应答。**服务端的返回均为本次构造**，没有写真实数据库，没有创建用户工作库，也没有运行模型或加载录音。

| 正文响应 | 等待期间 | 收到响应后 |
| --- | --- | --- |
| 503，测试用的 `note_unavailable` | 两个按钮的 disabled 均为真，计算出的透明度都是 0.48 | 原保存回执仍可见，两个按钮重新可用，透明度为 1 |
| 401，`unauthorized` | 同上 | 保存区不再显示，回到连接表单，输入框为空 |

两档页面宽度 320 与 1280 像素各执行这两条路径，先做一次记录，再重跑一次。每次只发出一个保存请求。界面中的回执来自模拟返回。记录中的 503 是测试输入，不表示服务端已定义同名故障；此处要观察前端处理普通错误时会做什么。

[界面代码](../../labs/114-multimodal-evidence/ui/src/EvidenceApp.vue)在 `action` 的 `finally` 里重置等待标记。捕获错误时，`fail` 还会检查错误码。连接已失效就走 `disconnect(false)`，清除连接和编辑器里的回执。两种情况下都完成了清理，读者接下来能做的操作不同。隐藏回执也不能推出磁盘上的笔记已丢失。

## 证据和复跑

[浏览器步骤](evidence-buttons-20261230.js)逐项核对两个按钮的文字、禁用状态和透明度。结合[取件程序](evidence-buttons-20261230.py)核对被测版本和界面文件，八张状态截图仅留摘要。[观测记录](evidence-buttons-20261230.json)保留请求方法和路径，不写入连接值。重跑比较各状态和响应分支，不要求每次截图相同。

[Markdown 与搜索核验](evidence-buttons-20261230-render.mjs)对照原页，除这一道自查外原字节保持一致。两种渲染都保留十个标题位置和两种失败解释。见[本次渲染摘要](evidence-buttons-20261230-render.json)。下载清单、搜索、消息和笔记的 26 项 Node 测试通过。第一次实测的三个网页和 1,212 项 Node 测试仍对应改答前的版本。新答案未再做整站构建。[旧回执复核程序](browser-notices-20261230-audit.py)按原提交检查三页渲染当时的程序和 19 份输入，再检查本次答案改动的前后摘要。最初采集程序仍在 `a13e73793`。

在作者库根目录，将 `$cli` 指向已安装的 Playwright CLI 入口脚本，运行以下命令。

```powershell
python -B -X utf8 research/first-edition-review/evidence-buttons-20261230.py $cli
node research/first-edition-review/evidence-buttons-20261230-render.mjs
python -B -X utf8 research/first-edition-review/browser-notices-20261230-audit.py
```
