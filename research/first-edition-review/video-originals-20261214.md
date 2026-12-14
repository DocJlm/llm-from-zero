# 没有上游缓存时，视频练习能核对什么

2026-12-14。复制了包含网页、脚本、测试及实际用到的项目材料的隔离目录，刻意不放 .references。原来的 video-time.test.mjs 在打开 Qwen3-VL 配置文件时收到 ENOENT。配置的原始字节存在于制作环境，但按项目约定不能把上游快照混入仓库。

## 十条来源逐条核

[练习导出器](../../scripts/build-video-time-examples.py)读取九份本书输入和一份外部配置。这次保留已保存的导出 JSON 和生成器。新[检查程序](../../scripts/verify-video-export.mjs)先核固定导出记录的 SHA-256。按照它所列的长度与摘要读取网页 JSON、生成器、九份本书输入。检查网页中十条来源的顺序和字段完全对应，并要求上游清单里的型号、固定提交、路径、长度、SHA-256、Git 对象标识与请求入口全部匹配。

[Qwen3-VL-2B-Instruct 配置原件](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct/blob/89644892e4d85e24eaac8bacfd4f463576704203/config.json)有 1,505 字节。收到原件时再按原始字节核 SHA-256，按 Git blob 格式核 SHA-1，最后直接对照文本配置里的层数、键值头数、头维度和最大位置数，以及视觉配置中的图像块边长、时间块长度和空间合并尺寸。未获取权重或运行模型。

| 环境 | 命令 | 实际结果 |
| --- | --- | --- |
| 没有 .references 的隔离目录 | node --test tests/video-time.test.mjs | 43 项通过，明确打印外部配置只核了来源记录。 |
| 同一隔离目录，有网络 | node scripts/verify-video-export.mjs --fetch | 从指定提交取回配置，核原件与七个字段。结束后仍无 .references。 |
| 有本地快照的原工作区 | node scripts/verify-video-export.mjs | 严格读取本地原件，与网络结果一致。 |
| 原工作区全部 Node 测试 | node --test --test-concurrency=3 tests/*.test.mjs | 705 项通过，零跳过。 |

[核验记录](video-originals-20261214.json)保留输入与输出摘要。[测试中的反例](../../tests/video-time.test.mjs)包括少一份本书材料、读取权限错误、等长但内容错误的配置、改过一个字节的网页导出。这些均须失败。只有普通离线检查遇到原配置不存在时才走清单核对，两种严格命令都要求原件可用。

这是一次对读者检出的修复。隔离目录当时另有一项流匹配报告的版本差异，属于候选源码的路径处理。上表 705 项是原工作区结果，不能据此推断整套候选源码已验收。
