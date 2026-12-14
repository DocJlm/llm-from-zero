# 8089、11434 和 8080 分别属于哪里？

[handy-ollama 的安装篇](https://github.com/datawhalechina/handy-ollama/tree/8993b28f69a48541bf22d09dda4169fb409294aa/docs/C2)里出现过三个端口。图 1031 在桌面容器管理器中把宿主机 8089 映到容器 11434。图 1032 在运行列表中也能找到这对数字。再下一张，端口变成 11434 对 11434，容器名称和标识也换了。把三图读成连续的一次实验，就容易认为进入容器后配置自动改变了。

还有一个 8080 出现在 Windows 篇的环境变量表。表中把 OLLAMA_PORT 作为单独的端口开关。截图 1017 给出了安装器版本 0.3.0，因此可以查到当时的实现，并在独立进程里检查解析结果。

## 同一个地址，换一种写法

分别取 [v0.3.0 的 getOllamaHost](https://github.com/ollama/ollama/blob/v0.3.0/envconfig/config.go#L297-L339)、[v0.5.7 的 Host](https://github.com/ollama/ollama/blob/v0.5.7/envconfig/config.go#L19-L54) 和 [v0.12.11 的 Host](https://github.com/ollama/ollama/blob/v0.12.11/envconfig/config.go#L19-L57)。每个函数配上它使用的类型、变量或取值函数，核对源文件 Git 对象后本地编译。每行在三个版本各跑一次，表内是实际返回的端口。“未设”表示变量不存在。

| OLLAMA_HOST | OLLAMA_PORT | 三个版本的端口 |
| --- | --- | ---: |
| 未设 | 未设 | 11434 |
| 未设 | 8080 | 11434 |
| 127.0.0.1 | 8080 | 11434 |
| 127.0.0.1:8089 | 8080 | 8089 |
| http://127.0.0.1 | 未设 | 80 |
| https://127.0.0.1 | 未设 | 443 |
| http://127.0.0.1:11434 | 未设 | 11434 |
| 127.0.0.1:80000 | 9000 | 11434 |

三个解析器都读取 OLLAMA_HOST。单独给 OLLAMA_PORT 赋值没有改变解析结果。最容易忽略的是第三行和第五行，显式写出协议又省略端口，默认端口也会跟着变。[官方 FAQ](https://docs.ollama.com/faq)给出了如何在服务进程的环境里指定地址。上表只对这三个版本的函数负责，未启动任何监听器。最后一行检查的是无效端口的回退值，旧版另返回错误，两个较新的版本向标准错误流发出提示。

## 读懂三种“已经设置好了”

- 图 1022 填的是模型目录。图 1023 证明新终端可以读出它。检查后台服务时还要确认启动该进程的用户、环境和启动时间。相同道理，任务管理器中的启动项状态和某个时刻的进程列表也应分开看。
- Linux 篇第 141 行使用 systemctl enable。按 [systemctl 的说明](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html)与 [Ollama 的服务步骤](https://docs.ollama.com/linux)，单独启用并不保证此刻启动。图 1025 的安装输出提示没有检测到 GPU，图 1027 的服务端却列出 4090，未将两份画面当作同一环境的连续测量。
- Docker 篇先区分镜像标签，随后给出一条带卷和端口映射的命令，里面没有单独传入加速设备。[官方 Docker 说明](https://docs.ollama.com/docker)区分 CPU、NVIDIA 和 AMD 运行参数。镜像已拉取、设备可见、请求在该设备计算各需自己的证据。

[第 13 编的本地运行课](../../docs/zh-cn/course/13-inference-deployment/local-deployment.md)也可用这组问题复核读者实际看到的状态。没有把上游的安装、开机启动或系统环境修改命令拿来执行。

## 来源和复核

[逐图观察](handy-ollama-host-20261214.jsonl)对照五篇原文，1006–1033 共 28 个路径。Datawhale 快照提交为 `8993b28f69a48541bf22d09dda4169fb409294aa`，仓库元数据未识别许可，另核[仓库 LICENSE](https://github.com/datawhalechina/handy-ollama/blob/8993b28f69a48541bf22d09dda4169fb409294aa/LICENSE)为 CC BY-NC-SA 4.0。三个 Ollama 源码版本各自的 LICENSE 均为 MIT。这里只提交原创观察、校验脚本和[核验清单](../manifests/handy-ollama-host-20261214.json)，未收录上游截图、程序原文或二进制文件。

需前批台账、固定语料、Pillow 与 Go。本次用 Go 1.27.0 windows/amd64，每个版本编译一次，只用标准库。把每个版本的 envconfig/config.go 和 LICENSE 作为同级文件放入 `.references/handy-ollama-host-20261214/版本号`，版本号含开头的 v。若 PATH 中的 Go 较旧，可仅为本次检查指定 OLLAMA_AUDIT_GO 为编译器完整路径。在根目录运行 `python -B -X utf8 research/reading/handy-ollama-host-20261214.py`。
