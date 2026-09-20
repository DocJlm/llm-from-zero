# 第23批：镜像核对检查点

累计1490唯一记录路径：876 full_text_read、367 duplicate、241 non_tutorial、6 partial。这里包含16份原manifest之外补读的辅助资产，不能把该数与manifest文件总数直接相减。manifest队列剩67未读（algo41、DIY26），另6部分未补齐。

本批主要工作是实际源全文已读后的网页镜像核对：229份经确定的链接/标题/Notebook展示转换逐字一致；35份不一致，全部差异文字与代码已补读。26份旧站迁移页仅导航，不计正文。量化casebook/walkthrough补读；3份转换维护脚本全读。台账language-batch23a—g；完整比较差异保存在language-mirror-deltas.txt，待处理报告language-mirror-pending.json是检查时快照，阅读状态以最新队列为准。

新增full_text_read中9份是存在实质代码/测试变化的网页版本，2份为独立量化正文；因此本批不是新增298篇独立教程。未变语义镜像按duplicate，其scope明确源全文+差异阅读方式。

新增问题：21网页decode一维输入shape不符承诺；22网页删重复prefill和索引校验、练习先修改长度破坏OOM原子性，共有block_size=1边界错误；24新叶练习不标terminal；34删非法token校验；66吞吐基线0静默返回0、错误改包装成TODO；67报告丢决策/下一步字段；68测试用后定义helper；69删workload_id一致性校验、hit_rate字段改名且已有前缀链键缺陷；71测试重复参数抛TypeError却只捕ValueError。42的352MiB/8GiB/s例子写错单位换算，正确约42.97ms。

重要范围：SVG/图片尚有未视觉检查项，所有相应scope仍保留；静态读代码不等于执行验证。没有运行任何上游脚本/服务/训练，没有编辑站点。继续余下维护/验证文档、DIY英文与PDF，不以此检查点结题。
