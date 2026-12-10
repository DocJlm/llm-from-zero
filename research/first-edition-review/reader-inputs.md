# 从问答文件读出缺标，再从网页下载完整 Notebook 实验

[第 205 节](../../docs/zh-cn/course/02-computer-python/text-files-and-json.md#missing-answer)的三个交互式表达式在隔离 Python 进程中依次得到 `True`、`False`、`4`。测试集中三个字段都是 JSON `null` 的有 3,493 题，三个字段都是字符串 `"null"` 的有 1,464 题。两组都没有可用金标。训练集 31,690 个答案与相应段落的包含终点字符切片全部相符。[上游数据实核与阅读范围](../reading/leedl-qa-labels-20261210.md) · [正文表达式回执](reader-inputs-source.json)

[第 210 节](../../docs/zh-cn/course/02-computer-python/notebooks-and-scripts.md)提供[独立实验包](../../docs/public/labs/notebook-state/notebook-state.zip)。19,933 字节，含 16 个成员。按相同文件与顺序重新打包得到相同摘要。实际解压后的 Lab04、Lab06 直接在同一项目里使用，两次新内核各执行十个代码单元，清除的输出能重新得到；第八个代码格与独立脚本的五个汇总字段一致。包中的十项 Lab04 测试通过，尝试覆盖首次生成的报告时原字节保留。[可复查的生成与运行入口](notebook-state-pack.py) · [精确文件与内核输出](notebook-state-pack.json)

本次使用固定版本的 nbformat、nbclient、ipykernel，通过本机回环接口与新内核通信。JupyterLab 的菜单与手动乱序运行另有[此前的实际界面记录](../notebook-state-review.md)。此次包里没有解释器或 Jupyter 依赖，首次安装按读者页的依赖清单进行。

普通构建 `96dc26e41` 通过 618 项测试。175 个分组与全量索引在 476 条查询上结果一致，新增三条均首位命中。9,165 个目标均能定位，20,029 处公式已核对。246 个页面的下载链接共指向 149 个现用 ZIP，逐份读取成功。320、390、1280 像素三个模拟视口各测三档字号，实际打开答案、刷新、重新搜索，从第 210 节按回车下载。直接读取浏览器的下载流，三个文件与包内回放用的原件 SHA-256 一致。构建仍有大分块提示。[构建](reader-inputs-build.json) · [测试](reader-inputs-test.json) · [搜索](reader-inputs-index.json) · [浏览器与文件回执](reader-inputs-render.json)
