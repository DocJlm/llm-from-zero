# Lab87原创输入冻结

这些是作者预先给定的教学原件、四次目标快照和错误样例，不是模型输出或实验观察。冻结时还没有index.py/test_index.py；expectations.json中的次数来自对来源身份与缓存键设计的手工计数。

C01-v1和MIRROR字节相同但doc_id/权限不同；原件中的标题不会替代manifest身份。C01两版及EMPTY保留CRLF，其余原件为UTF-8/LF。边界输入包含组合重音、U+2028和单独CR，这些码点不能由编辑器自动替换。

invalid-inputs.jsonl每行保存完整坏输入；hex仅用于非法UTF-8等原始字节。I23/I24为完整坏缓存信封，不是一次真实缓存命中的记录。测试还需从实际缓存做受控损坏，检查错误不推进active。

九个来源修订文件、八个边界原件和三十条坏输入已经写出；尚未执行完整索引。实现不得读取expectations.json来构造输出。完整设计见research/reading/application-index-lab-design-v2.md。
