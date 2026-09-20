# FlashAttention 1208 原始资料交接

2026-09-20。本批完成采用范围研究和候选实验设计；不包含正式章节、Lab实现或执行成绩。当前研究文件在本清单冻结后停止修改，root可持续私有备份；`.references/`保持忽略。

## 交付与真实范围

- `training-systems-flash-attention-reading.md`：48页逐页台账及前置笔记、源码/后续博客的实际范围。FA原论文v2为34页，FA2 v1为14页，所有TXT与整页PNG均实际看过；涵盖两篇全部正文、附录、图表、算法与引用列表。被引文献不计全文。
- `training-systems-flash-attention-notes.md`：原创中文技术笔记，m/ell/u合并、空块/空行、因果与长方形mask、反向D和重算、IO条件、FA2分工、性能测量边界。第9节保留固定FA2排印核对；正文应教正确推导，不写成上游问题清单。
- `training-systems-flash-attention-design.md`：5×7原创CPU机制fixture及10组必要检查候选；另有官方真实FA2 GPU环境、同算子正确性、计时/显存、保存和失败合同。只设计，没有执行，不占用Lab编号。
- `training-systems-flash-attention-acquisition.json`：10份直接获取源的URL、版本、SHA、字节、实际阅读状态。
- `training-systems-flash-attention-source-inventory.json`：108个缓存文件精确字节身份，共16,652,709字节。包括两PDF、48TXT、48PNG、6源码小文本、2博客HTML及2提取TXT。清单仅证明身份，阅读范围以台账为准。
- `training-systems-flash-attention-freeze.json`：上述研究产品（含本交接）的身份以及108源身份；不包含自身，避免自哈希循环。其自身SHA在最终工具输出/交接消息登记。

## 固定身份

| 对象 | SHA256 |
|---|---|
| FA 2205.14135v2 PDF，2,630,825字节 | ca7f9fda10b90fc05dd291a3accc85e9c1a4a860b99b31928dab03ed3fcb14e4 |
| FA2 2307.08691v1 PDF，1,660,578字节 | 4aa8935dfacaf6ae8c68f772ca92f730154a0dd0e1bceeb59c7bc56c512d5868 |
| notes.md | bc9282ab2810d5769a86cee6730b3298e9a7e7b5063a383c77d97f674eb5a9eb |
| design.md | 6085ce11ac7708aa8da5c8215f9463b0dae7c6267167409ae978d5c40c7aa11c |
| reading.md | 2742d9c1cac2f0687027a9a33a63b1f14f05d3c307f156338d37ee8bc4430a4e |

官方仓库固定 `edb5c76ee329b18ed95d1f7ea9aa522a1331ab7d`。README589行、softmax.h189行、mask.h214行全文；flash_fwd_kernel.h50–135/274–445、flash_attn_interface.py1156–1245、test_flash_attn.py182–308/1460–1587。其余实现未审，不声称已验证GPU kernel。源码是2026当前快照，不冒认2022/2023实验当时版本。

## 审读发现与采用建议

1. FA2 v1物理p6算法1第10行，原PNG确实在exp(m_old−m_new)对角矩阵外印了逆。前后定义是未归一化累积，正确式应乘不取逆的缩放；p4已归一化O的公式也存在对应不一致。notes记录p3/p4/p5/p6/p7原页位置、定义、形状与ln2纸面反例。固定softmax.h157行实际用prev−cur缩放无逆，仅作补充证据。本轮没有新算术程序或上游改动。
2. 固定d、M时Θ(N²d²/M)仍是关于N的二次，不教成attention整体线性时间；线性的是不物化整张中间表时的额外保存量。SRAM抽象容量与实际每块共享内存/寄存器不能混用。
3. “精确attention”指相同算子，不意味着与另一路实现逐位一致。dropout、长方形因果对齐、padding、Q/K/V精度与后端选择先一致，再谈差值或速度。
4. 全mask行的零输出是接口扩展合同。固定源码的LSE±∞含内部哨兵，CPU教学宜输出valid=false和null，不拿内部哨兵当数学概率分母。
5. 官方当前已包含FA4。两篇FA3/4作者博客完整文字实际读过，但图像像素和两篇后续完整论文未读，只采用有限的硬件发展方向，不采用其性能图或复杂新公式。没有为了“最新”扩大本章为全部内核技术调查。

## 实际检查和未完成项

- 对10份直接获取记录逐项重新读字节核SHA/长度，均一致；108源清单由实际文件生成。最终freeze再逐项核产品与源。JSON配置块做语法静态检查，属于资料检查，不是CPU数学执行。
- 完整页面阅读使用已有bundled pypdf提取与Poppler105dpi PNG；有旋转文本警告，已逐页另看图。FA2 p3/p4/p6在写notes时又定点查看PNG，确认不是TXT提取误差。
- 网络只做arXiv/作者/官方仓库只读获取。GitHub commits API限流后只读`git ls-remote URL HEAD`查询上游身份；没有项目Git修改/提交/push。
- 未import Torch，未运行上游Python/测试，未装依赖、编译、训练、GPU或benchmark。没有记录硬件实测；全部课堂数字来自标明条件的原表或纸面算术。
- 正式章节尚未制作，设计也未获执行编号。未来若写GPU可运行脚本，需要按design锁实际环境并核对应接口；不能把研究期间设计称已通过CPU/GPU检查。root可裁剪设计，不影响已完成的原文研究。

本批没有需要用户确认的阻塞；研究任务完成。后续写作只采用本书需要的内容，优先与1203/1206和第9编既有解释衔接。
