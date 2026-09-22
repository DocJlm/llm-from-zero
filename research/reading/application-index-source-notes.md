# 1505来源接读：文档、行范围与原文位置

2026-09-22，root。前一Goal回合为progress：91ac67a已将1504正式接入并保存实际网页验收。本回合开头核工作区干净、HEAD一致。1505仍为研究与候选制作，不增加正式页面数量。

采用范围、具体行段和文件身份见application-index-source-ledger.json与manifests/application-index-sources.json。原件在.references，不提交。下面把实际阅读、代码探针与尚未完成的索引实现分开。

## 1．Datawhale教学材料的接续

固定仓库datawhalechina/all-in-rag，commit `583a61b09869bc3afc4552289171f6ec188f2c76`。已有systems-batch03记录两篇教学文字全文；本轮不是据记录直接宣布自己读过，而是再次实际全文读chapter2的04_data_load.md和05_text_chunking.md，连同四个code/C2脚本、两张配图。八个文件SHA与旧manifest一致（77612d），未改上游文件。

数据加载篇234行含内嵌代码、两表和练习全部读到。它把“文字提取—元数据—统一结构”放在一起，适合作为教学观察；但列元素名不等于验证页码/阅读顺序正确。本书将给能回切原文的完整小例子，避免只打印元素数量。厂商比较表的GPU/许可/架构结论不是本章采用内容，不为它们展开所有产品审计。PDF策略练习已读，未执行OCR、partition或下载模型。

分块篇298行分批读完；其中一次合并输出中部截断，251行至末尾另读闭合。教学优点是先解释上下文不足与多主题混杂，再比较切分方式；本书采用自己写的C01版本更新问题，不复制原游戏、医疗或商业案例。关于“必然精准召回”“语义切分更智能”“结构解析等于深度理解”的表述不作为技术保证。

几个具体差异值得保留：

- 正文递归例用split_text(docs)传入Document列表，配套03脚本却使用split_documents(docs)；两者不能混称同一可运行示例。
- 正文chunk_size=200旁写100字符；后文又说CharacterTextSplitter必要时硬切，与前面保留超长段落说明不一致。只作为教学疑点，本章不采用该版本未锁定的实现。
- 四个配套脚本实际仅加载/切分并打印若干内容，未输出原始字节校验值、可靠坐标或索引更新清单。本书新增这些是原创设计，不能说上游已提供。
- 中文默认句边界、百分位阈值、长块和重叠仍需具体实现/评价。字符数与token数、保存metadata与实际给模型拼上下文分别处理。

配图2_1_1为Unstructured官网截图，仅说明界面，不能证明解析能力；2_2_1为彩色文本块示意，能看到边界/颜色，但图本身没有完整参数和质量评价。两图本轮实际查看，未观看截图中的视频或访问产品页面。上游脚本的PDF/txt输入及外链不在本轮新增阅读范围。

## 2．CommonMark与GFM的采用小节

[CommonMark 0.31.2](https://spec.commonmark.org/0.31.2/)只采用2.1、2.3、4.2、4.5、4.8、4.9，另实际读2.2开头。上述指定完整小节的说明和全部示例已读；不是全23,070行提取文本通读。HTML与保留空行/代码缩进的提取文本均固定。

2.1定义本规范的character为Unicode码点，行尾只有LF、单独CR和CRLF；U+2028不是这里的行尾。规范不指定输入文件编码，故Lab必须自己声明UTF-8。2.3要求把NUL替换为U+FFFD；为保证材料不被悄悄改字，本Lab拟在入口拒绝NUL，而不是把这种应用政策说成CommonMark规范。

ATX标题是1–6个井号后接空白/行尾，最多3空格前缩进；四空格可能成为代码。标题内容会去边缘空白并作为inline解析，`#C01`不是该定义下的标题。同名标题可以多次出现，标题文字不能当唯一ID。

围栏须至少3个同种反引号或波浪号，结尾类型相同且长度不少于开头；内容作为字面代码而不再识别标题。未闭合围栏在容器/文档末尾结束，是规范接受的Markdown，不能将它称为解析器“没报错的语法bug”。索引程序是否拒绝这种材料质量问题，应另有合同。

段落原文与inline内容不同：初末空白可能去掉，行内标记可能转换；空行大部分不生成内容token，但它们在原文中的位置仍真实存在。源码定位应基于原文和明确坐标，不用渲染HTML重新搜索相同一句话。

[GFM规范](https://github.github.com/gfm/)页面标0.29-gfm/2019-04-06，仅完整接读4.10 Tables及Example198–205。表有一行表头、分隔行和零或更多数据行；转义管道符可以在单元格内部出现。表头与分隔列数不一致时不认表；数据行列少补空、列多丢掉多余单元格。后一条对资料索引很重要：渲染能成功，不代表原始每个数据都出现在解析内容里。本文不会复制规范大段示例作为课程正文。

## 3．实际采用的解析器代码

使用[markdown-it-py 4.2.0发布包](https://pypi.org/project/markdown-it-py/4.2.0/)。PyPI元数据提供wheel地址和SHA，下载字节核对后才安装，依赖mdurl0.1.2。实际解释器Python3.13.7；包要求>=3.10。许可证MIT已读，原包不提交；若后续改编其实现，须保留相应归属，不把原代码充作原创。

只读了采用部分：main.py构造/configure/规则选择/parse；Token字段及序列化；完整normalize、heading、fence、paragraph、table、commonmark preset、ParserBlock；StateBlock构造/行缓存/push及getLines/is_code_block。未称全部包、所有inline解析、mdurl、renderer或插件已审查。文档Using页是选读，不是整站通读。安装后的十份相应文件与wheel解出字节一致。

实际数据流是原始str先经core normalize，再建立StateBlock的行缓存。normalize将CRLF/CR变LF、NUL变U+FFFD；不是只改变显示。StateBlock以`\n`建bMarks/eMarks，按Python字符串下标取位置，额外放EOF哨兵；不使用Python str.splitlines的更广行分隔定义。

Token.map只给`[line_begin,line_end]`。heading把end设为start+1，paragraph/fence/table把end设为下一未包含行，本次采用的是零起点半开行范围。map不等于精确词语/单元格字符范围；inline子节点常为None。Token可由用户构造，字段存在本身也不证明来源正确。

content有多处变换：heading和paragraph做strip，围栏内容可去缩进，table做单元格拆分、去边缘空白和转义处理、补空/略过额外列。因此本章拟用map选择**规范化Markdown原文的块范围**，保持body为该文本的连续子串；用于标题或表头的附加上下文单列范围，不能把拼接后的search_text伪装成一个连续原文span。

commonmark preset默认含HTML但不含table。实验显式设html=False，再enable("table")，不称完整GFM实现，也不启用linkify或额外插件。table源码中的歧义检查解释了为何某些以“- 空格”开头的短分隔行会成为列表；不能仅凭网页示例结果猜成“所有表格分隔符必须三个横线”。

## 4．Unicode坐标与显示单位

[Python3.13 Unicode HOWTO](https://docs.python.org/3.13/howto/unicode.html)选读Encodings、The String Type的采用段和Comparing Strings。str的码点序列与编码后字节分开，strict/replace/ignore会产生不同解码结果。normalize/casefold也可能改变长度，不应把处理后下标直接套回原文件。

HOWTO中“UTF-8可处理任意码点”的概括不够严谨；严格UTF-8不接受代理码点编码，本轮实际对ED A0 80解码得到UnicodeDecodeError。规范化描述也不能笼统理解为“都会合成单字符”：NFD示例做分解，NFC与NFKC用途不同。Lab拟只做有显式映射的换行处理，不默默NFC/NFKC或casefold。

[UAX29 revision49](https://www.unicode.org/reports/tr29/tr29-49.html)本次页面明确Unicode18.0.0/2026-09-01，实际接读版本头和§3开头，以及表1a前部；没有通读全部边界规则或实现字素簇算法。它明确码点与用户感知字符并非一一对应，字素簇本身也只是近似且不构成字节长度上限。

本环境unicodedata为15.1.0，不能把几个常见字符的探针称为Unicode18完整符合性测试。正文会明确用UTF-8字节与Python码点计位置；显示字符和token另讲，不将它们换算成一个固定倍率。

## 5．本次真正执行了哪些探针

`probe-application-index-parser.py`运行17份原创输入、23项限定核对，全部首次通过（787d26）。原文、UTF-8十六进制、规范化文本、完整token树、map回切片段、版本及十源码身份保存于application-index-parser-probe-v1.json。它不是Lab87，不涉及索引更新、检索、embedding或模型。

最能影响下一步设计的观察：

1. CRLF/CR归一后map仍是行范围，但原文件字节位置必须另外映射。
2. 围栏里的井号不成为标题；没有闭合围栏也会产生fence token。
3. 表格转义管道符的inline内容变了，多余单元格在token内容中消失；必须保留原始行与质量条件。
4. U+2028使str.splitlines分成两行，解析器却只有一行。后续行边界表必须按规范化文本的LF建立，不能用splitlines冒充同一算法。
5. 中/A/emoji/e+组合重音/句号/换行这个输入为7码点、15 UTF-8字节；NFC可以把两个码点合一。数量差不意味着token数或模型难度。

## 6．获取过程中的真实失败

首次采集器把wheel也按HTML后缀处理，下载已完成但UTF-8提取失败。修正后缀与Content-Type判断，直接对已下载字节核PyPI SHA，写成真实wheel并解出源码；不重复下载已成功的六份页面，也不把解码失败当联网失败。原异常保留在acquisition_processing_error。

几次宽输出发生中部截断，采用段已用有限范围补读；不将列表搜索命中当正文阅读。注册记录只写上述实际范围，不批量改旧Datawhale全库阅读状态。

## 7．下一步采用方式

1505先讲四层对象、稳定资料ID/内容与索引版本，再给一段能手算原始字节和码点位置的文本。Lab87要冻结规范化映射、支持块类型、body与context范围、版本和访问元数据、增量/full重建对照。新规范阅读与17探针为这些设计提供依据，尚不证明整个索引管线完成。
