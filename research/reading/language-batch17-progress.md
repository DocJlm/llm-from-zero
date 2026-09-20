# 第17批阅读检查点

本批20份独立正文全文：Part02的81/84/85/86；Triton01—14（含06.5设计练习，共15份）；CUDA Ring-AllReduce深挖1份。另18个预留/导航文件实际全文后归non_tutorial。逐项记录language-batch17a—f.jsonl。

累计1050路径：764全文、112去重、168非教程、6部分；剩余507未读（algo481、DIY26）与6部分/图表缺口。读取未执行代码、没有测得性能数字。网页外链和工业性能声明未由本批核实。

## 关键内容与错误

- Part02所有00—89原始Notebook及11组导航已读；Reserved72实际有正文，77/78/82/83/87—89实际占位，不能按名字批量标已读教程。
- Triton03 RMSNorm三维输入展平未改stride，可能越界；07 RoPE奇数维/批次cos映射/原地与连续复制契约缺失，性能基准一边clone、一边重复旋转输入，不公平。
- Triton08 FlashAttention、10 W8A16缺全部尾mask而wrapper接受任意shape；08不能将多batch/head简单flatten后算Attention。
- Triton13默认全是PyTorch reference adapter，noncausal MHA，参考测试复用同函数；不是完整Llama3或已完成Triton集成，性能文字过度声称。
- 若干页将tl.load一概说成shared SRAM、将mask无other说成越界读、把tl.arange非2幂说成仅性能下降，需修正。
- Ring公式2(N-1)/N*S是每rank发送量，不是全网总量；全网2(N-1)S，延迟随轮数增加。

## 下一步

完成Triton组导航（仍未读），进入CUDA真实Notebook15—21及短补充页。随后topic_discussion、benchmarks等正文/脚本与docs镜像差异去重；DIY英文和PDF/图表保持待读。
