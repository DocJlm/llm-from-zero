# 第41批：base PDF 421—450

新增30物理页全文与逐页视觉，累计文字1—450/600、视觉4—450，仍partial。5段记录追加language-base-pdf-segments.jsonl，1557路径计数不变。C14的01_test.py、01_main.py、ner_deployment/main.py、predict.py完整静态复核。

与课程相关：空白输入原拟返回400，但被except Exception改成500；async路由中同步预测阻塞事件循环；startup是每进程一次，444页图明确3 workers加载3份模型。模型产物应包含词表、标签与路径契约。资源不按CPU核心数机械设worker。435页混淆出站HTTPS与入站443，uv索引/版本锁定也不能混为同一件事。

云厂商、FinalShell与镜像服务只读固定PDF范围，未访问产品、安装脚本、租用资源或扩张外部调查。本书不会按这些工具目录组织内容。截图可见界面/日志与外部网站原文分开，后者未计阅读。

下一段451—600待续；历史图片缺口保留。
