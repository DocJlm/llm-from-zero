# 来源、许可与执行范围

[Cola-DLM固定源码](https://github.com/ByteDance-Seed/Cola-DLM/tree/7d1daeea1455a6cb9e23ddd4f06b8a2e59e63a8c)按仓库Apache-2.0和NOTICE记录归属；快照在`.references/`，不随本批提交。当前脚本执行已阅读的源函数/小VAE模块，未修改上游文件。正式包若复制实现须保留许可、归属及修改说明。

[HF固定配置](https://huggingface.co/ByteDance-Seed/Cola-DLM/tree/c1eafdd9cfd8064aeb917d569ef70a075b353eed)只获取metadata、两config与params；无模型权重。

[einops 0.8.1](https://pypi.org/project/einops/0.8.1/)为Alex Rogozhnikov的MIT许可纯Python库。官方wheel摘要与PyPI metadata相符，原许可保留在ignored解包缓存。没有向现有环境安装；不将这31个依赖文件标为已读或提交。

控制流程替身、逐格oracle和评分fixture由本书原创。包内展示的`rendered`模板来自所调用的上游函数，属于来源证据，不称原创教学例。公开6968条既有响应只在ignored副本评分，提交仅有摘要、计数及处理日志，不重新发布整份上游数据。真实小VAE仅随机权重9,800参数，没有训练或Cola预训练模型生成成绩。
