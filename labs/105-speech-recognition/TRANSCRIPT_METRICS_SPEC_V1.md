# Lab105 C：转写误差、标准化与覆盖的执行前规格

2026-10-16。默认纯CPU作者材料，无波形、模型输出、识别、权重或GPU。保留此前A/B全部证据。本轮f3d77d复读Whisper正式论文物理18/19页附录D文字，旧完整27页不新增计数；固定normalizers源码3398行阅读中的采用部分复用。原English/Basic规则在新成对材料上执行，原文件不改，不跑旧B1。

## 算法与报告合同

编辑距离按参考单位序列R到假设序列H，允许匹配0、替换S=1、删除D=1、插入I=1；不提供调换操作。原创DP保存全表和编辑脚本，回溯按匹配、替换、删除、插入的次序打破并列。下标基于原单位数组，不用补齐字符串猜位置。独立oracle对短序列枚举所有对齐步法，不调用DP；另独立执行脚本并核单位、索引及重建结果。单位必须为list/tuple中的非空字符串，拒绝直接str输入；默认最多1000000网格单元，参数必须正的非bool整数。

每份比较保存reference/hypothesis原文、normalize后字符串、实际单位数组、N/S/D/I/匹配数、编辑脚本、距离和比例。N>0时rate=(S+D+I)/N，可大于1；N=0时rate=null，另外保存插入数，包括双方空时也不伪造0/0比例。这是本实验约定，不冒称所有评分工具的空参考约定。

语料总分有正总N时为全部已评分行错误之和/总N，**包含空参考行的插入**；全空参考语料总比例null并报告插入数。macro仅平均N>0行的比例，同时显示被排除的空分母行数。没有把1-rate称为正确概率。

文字政策分别命名，不称只有一种标准CER/WER：

1. raw_codepoints：原字符串逐Unicode码点，空格/标点/大小写都保留。
2. nfc_no_space_codepoints：NFC后删除isspace字符，保留标点/大小写，再逐码点。
3. whisper_basic_no_space_codepoints：原BasicTextNormalizer默认参数后删空白，再逐码点。
4. whisper_basic_no_diacritics_codepoints：同上但remove_diacritics=True。
5. raw_whitespace_words：原文str.split；已经有空白切分政策，不宣称逐字节不变。
6. whisper_english_words：原EnglishTextNormalizer后str.split。
7. nfc_no_space_graphemes：NFC后由实际regex的\\X取扩展字素簇，排除纯空白簇；不把字素簇等同BPE或汉语词。

## 原始成对材料（全部作者自拟）

| ID | reference | hypothesis | 事先期待 |
|---|---|---|---|
| T01 | 看看这一页。 | 看这一页 | raw码点6→4、D2；Basic去空白5→4、D1；空白词切分1→1、S1 |
| T02 | I can't read twenty one pages. | I can not read 21 pages. | 原空白词N6/距离4；English后均i can not read 21 pages，距离0 |
| T03 | John's book | John is book | 原空白词N2/距离2；English后都john is book，N3/距离0；不称语义无损 |
| T04 | [noise] | 空字符串 | 原码点N7/D7；Basic后双空、N0/错误0/rate=null，保留标准化导致空参考的事实 |
| T05 | 空字符串 | 你好 | N0/I2/rate=null，不能丢掉插入 |
| T06 | Read Page 3. | read page three | 原空白词N3/距离3；English后read page 3、距离0 |
| T07 | café | cafe | 原码点与默认Basic距离1；去重音Basic距离0，说明政策改变比较 |
| T08 | é（U+00E9） | e + U+0301 | 原码点N1、hyp2、距离2；NFC后两边1项、距离0 |
| T09 | 👩‍💻（女人/ZWJ/电脑） | 👩 | 原码点N3/D2；NFC字素簇各1项/S1，单位政策改变分母 |
| T10 | 看 书 | 看书 | 原码点N3/D1；NFC去空白距离0；空白词2→1、距离2 |
| T11 | hello后换行world | hello空格world | 原码点N11/距离1；str.split两边相同2词，距离0 |

## 固定材料清单与作者尝试

条件名authored-baseline；时长为作者指定的合同字段，**不是音频文件测量值**。

| ID | reference | duration_ms |
|---|---|---:|
| A | 看书 | 2000 |
| B | 看看这一页 | 5000 |
| C | 空字符串 | 1000 |
| D | 请打开书 | 4000 |
| E | 今天下雨 | 8000 |

六条尝试：A/1/ok/看书；B/1/ok/看这一页；B/2/ok/看看这一页；C/1/ok/你好；D/1/error/author_oom且无hypothesis字段；D/2/ok/请打开书。E没有记录。每条保留condition/id/attempt/status，重试不是新材料。

主政策first_success按attempt编号取最早成功，与输入记录顺序和参考得分无关；备选last_success也仅按编号，必须另列政策。不能按参考错误率挑最好一次。重复(condition,id,attempt)拒绝；未知ID、混条件、非法status/attempt、ok无字符串hypothesis、error携带hypothesis或无error_code、重复manifest ID/非法时长均拒绝。不把错误/缺失偷偷转为空字符串。

主政策应选A1/B1/C1/D2：材料覆盖4/5，时长12000/20000ms，参考单位11/15；已评分子集N11/错误3（B删1、C插2），比例3/11。macro仅A/B/D，值(0+.2+0)/3=1/15。全清单尚未覆盖，所以正式全清单比例null。last_success选B2，子集错误2/11；不得冒充模型改善。

“缺失按空输出计罚”仅作显式附加政策：E增加4次删除，假设比例7/15；仍保持原始缺失状态，不当实际模型返回。E改为显式error时是failed；E真的有ok/空字符串时才是已覆盖的空输出，正式全清单N15/错误7/比例7/15。

## 17项核对

| ID | 预期与独立依据 |
|---|---|
| M01 | 看书→看报为S1；看书→看为D1；看书→看新书为I1；脚本独立重建目标 |
| M02 | 空/空错误0且ratio null；空→你好为I2/null；看书→空为D2/rate1；全空参考语料仍报告插入且总比例null |
| M03 | 二元字母表所有长度0..3的15串，两两225对；DP距离等于独立全路径oracle，脚本重建一致 |
| M04 | ab→ba距离2；按本回溯次序S2/D0/I0；oracle最优计数组合还包含S0/D1/I1，同一距离不唯一定位错误 |
| M05 | T01/T10的码点、去标点/空白、按空白词分母与距离符合上表 |
| M06 | T02/T06原始词距离4/3，原English规则后0/0；保存全部原文与中间文本 |
| M07 | T03原词距离2，标准化后0，不能从0推出语义等价 |
| M08 | T04标准化前后参考7→0；后者比例null，空分母单列 |
| M09 | T07重音政策、T08NFC、T09码点/字素簇及T11换行切分符合表；使用实际regex/normalizer，非BPE |
| M10 | 看→看书书书为I3/N1/rate3，即300%，不裁剪为100% |
| M11 | 两作者行N1错1、N9错0：macro.5，总分.1，不能混分母 |
| M12 | 清单/尝试主政策覆盖4/5、12000/20000、11/15；子集3/11、macro1/15；正式全清单null；空参考插入2 |
| M13 | 逆序输入仍选A1/B1/C1/D2；last_success仅按尝试编号选B2，子集2/11；原尝试全保存 |
| M14 | 缺失E、显式error E与ok空串E分开；仅最后是完整覆盖的正式7/15。附加缺失计罚7/15明确是假设政策 |
| M15 | 输入合同拒绝：直接str当序列、空单位、非法网格预算/超预算；重复manifest/非法时长、未知ID/混条件/重复attempt、非法attempt/status、ok无hyp、error带hyp或无错误码。保存每个拒绝例，不外推所有异常检测 |
| M16 | 作者词边界：w1参考1..1.4、hyp1.1..1.3；w2参考2..2.5、hyp2.4..2.9，文字都相同。四边界平均绝对误差.25秒、最大.4，容差.2秒通过2/4；IoU分别.5和1/9。按作者ID预配对，不含自动词匹配/说话人/模型对齐；双零时长union0时IoU null |
| M17 | 作者区间[0,30]与[10,40]时长和60、并集40、重叠20；重复相同窗口不增加并集。选择[5,12]、[40,45]并集12秒，不能把文件65秒全计已选；零长区间不贡献时长 |

时间与浮点比例容差1e-9，整数计数、脚本索引和文本精确核对。负/非有限时间或反向区间拒绝。指标函数只完成作者材料上的数学/政策验证，不产生真实CER/WER、时间准确率、说话人分数或性能结果。报告绑定规格、代码、原source manifest和完整作者输入，保留所有变换后的单位及选中尝试。
