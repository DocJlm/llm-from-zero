# 四个 TinyStories 发布项，实际取回几种文件

2026-12-11。先在 [Lab125 冻结的 14 项配置表](../../labs/125-tinystories-audit/facts-v1.json)中选出声明摘要重复的两对，再用原有发布者 API 快照核文件名、版本和长度。每个地址单独发起一次完整读取，不因预期相同而跳过第二份。本次四次取回的 HTTP 状态均为 200。文件按每块 8 MiB 读取，最后一块按余量读取，再验证已到文件末尾。每份同时计算整文件与逐块 SHA-256。未把权重写入教材仓库或下载包，也没有反序列化模型。

| 固定版本 | 每个地址实际字节数 | 每份分块 | 同一行的核对 |
| --- | ---: | ---: | --- |
| [单层普通](https://huggingface.co/roneneldan/TinyStories-1Layer-21M/tree/0d983335d1447a805aa0f4c0c440e257a0a87f44)和[单层 Instuct](https://huggingface.co/roneneldan/TinyStories-Instuct-1Layer-21M/tree/1132ffe264bcb45bd0cb86c370f41e7442fdcef1) | 268822634 | 33 | 整文件摘要一致，按顺序的 33 个分块摘要也一致 |
| [双层普通](https://huggingface.co/roneneldan/TinyStories-2Layers-33M/tree/f9cb5b1e9f9664843c179b9f7115d610c6df1be0)和[双层 Instruct](https://huggingface.co/roneneldan/TinyStories-Instruct-2Layers-33M/tree/aa1f924af0f074107f4332bad240a57fd17b02af) | 323394263 | 39 | 整文件摘要一致，按顺序的 39 个分块摘要也一致 |

两次单层取回的文件都以 `e4afe8f12f70` 开头的摘要标识。两次双层取回的文件都以 `b75ab0c9fbac` 开头的摘要标识。单层仓库的 `Instuct` 是原名。总共读取 1184433794 字节。版本页和实际文件 URL 分开记录。检索工具未能打开其中三个版本页，实际文件通过作者公开的固定版文件地址完整取得。[完整哈希与四个取回记录](tinystories-pairs-20261211.json)没有保存临时签名参数。

不能由一个普通名称和一个指令名称推导发生过两次独立的训练。若后续观测到同一份权重输出不同，要保留词表、模板、解码、随机性与执行环境，才能查是哪一项有差异。即使整文件摘要相同，也没有由此验证两个仓库的全部配套文件相同。四个地址加上[两份 1M 文件](tinystories-storage-20261211.md)共六个固定版本实际取过权重字节。其余八个仍按元数据证据处理。没有据此推断模型回答质量、训练过程或整组再分发授权。

[核对程序](tinystories-pairs-20261211.py)的四条取回路径以 `--stream` 在 64 位 Python 3.13.7 上执行。已完成的路径按本地取回记录恢复，不重复请求。无此参数时使用已保存的摘要复核分组、字节数、分块对应与本地固定 API 清单。32 位 Python 3.12.4 运行了这一离线复核，未重复下载。这里的附加检查不改变读者包中只用配置做算术的实验。
