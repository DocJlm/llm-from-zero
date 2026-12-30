# 把“净增”放回具体的题

这次只改[第 1510 课](../../docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md#prefix-or-rerun)一处小节，作者版本 `c4e5972db`。从“每次只返回一条”和“只看三条中的第一条”出发，用三道练习题展示两种计分的差别。和原表的关系见[复算范围](../reading/rag-prefix-20261230.md)，第 1510 课的来源列表、学习目标和实验入口没有改变。

## 先做题能不能看到题干

初稿把四列页码表和答案放在同一个折叠框。浏览器执行真实点击后，320 像素宽下两种字号的框内内容都超出 167 像素。第一轮检查失败，临时目录已撤去。改为题干逐条列出，读者可在展开答案之前看到全部三道题。

第二轮用[单页程序](rag-prefix-20261230.py)临时构建 VitePress 页面，使用书内 Markdown 选项、样式及实际组件。[浏览器程序](rag-prefix-20261230.js)检查 320、1280 两种宽度各配 17、22 两种字号。小屏用触控，大屏用键盘。确认题干在折叠框外可见，展开后复核两个算例，再收起并跳到原表，切到第一条和前三条，核对 69 与 76，随后后退到新小节。四种组合的题干、答案和页面均未测出横向溢出，页面生成了 44 处 KaTeX HTML。没有页面脚本错误、资源请求失败或外站请求。[记录](rag-prefix-20261230.json)保留程序和四张截图的摘要。程序退出后清掉预览、截图和构建缓存。此次未复建全书的生产页面。

## 搜索有没有落到题目

[搜索程序](rag-prefix-20261230-search.mjs)比较[前版读者清单](reader-delivery-20261230.md)对应的作者输入和本次改动，用同一套分词、索引、分片与客户端加载程序，在内存中重建两次。旧版 9,904 节的串行索引摘要与原记录相等。正文渲染与供检索的渲染均保留该课原来 59 个标题编号及顺序，只增加 `prefix-or-rerun`。

[新结果](rag-prefix-20261230-search.json)共 560 页、9,905 节、193 个分片。逐份复核分片内容、文件名和完整性摘要。所有页面的完整标题和 92 个指定目标均排第一。758 个常规查询中，“单”“的”“每次”各多一个命中，首项未变。另查旧的 222 个目标，217 个仍排第一，其余名次保持。新问句、重查三条、净增 7 题、原来命中的页，都在首项找到新小节。此处只测索引内容和查询结果，未测公网响应。

## 复查入口

在这次对应的作者版本、安装依赖的工作区执行。浏览器脚本的参数为本地 Playwright CLI 路径，操作结束不保留临时网页。

```powershell
node --test tests/paired-page-hits.test.mjs tests/reading-position.test.mjs tests/check-sparse-downloads.test.mjs
python -B -X utf8 research/first-edition-review/rag-prefix-20261230.py $cli
node --max-old-space-size=3000 --expose-gc research/first-edition-review/rag-prefix-20261230-search.mjs
npm run catalog -- --check-sparse
```

相关测试分两批通过 17 和 4 项。最后一条命令校验 553 篇内容和 7 个导航页，从本地 Git 读完 201 个 ZIP，共 882,863,663 字节，含 29 个单独附件。此时本地没有一份现用 ZIP 需要重新展开。
