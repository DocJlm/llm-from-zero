# 第95批交接：环境检查的层次

两份hello-gpu ROCm脚本全文（含49,351字符安装器全部内嵌Python/helper），加网站package.json和llm-deploy四份依赖/下载配置。systems-batch95-environment-layering.jsonl七条，其中package为non_tutorial维护配置；未执行shell、安装或GPU测试。

与本书直接相关：隔离Python包不等于隔离系统驱动/编译器；verify_env只列包/命令状态不证明实际GPU计算。full失败回退minimal可不锁版本，summary仍打印原请求版本；需要保存最终环境和最小计算检查。--venv自定义名与helper固定.venv不一致、非交互默认确认重建旧环境等是静态可见边界。上游GPU架构映射/7.13.0只记录为作者源码，不作当前官方支持保证。llm-deploy的GPT2下载缺revision，环境文件带Linux构建号和作者绝对prefix，应与跨平台复现区别。

累计1966记录/592独立完整正文；2935下载SHA全过；余1133（P2=677/P3=456）。继续llm-deploy detect/export全文；不扩张平台审计。
