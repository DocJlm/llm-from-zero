# 三份文件里的依赖为什么对不上

[第二编的练习](../../docs/zh-cn/course/02-computer-python/python-install-environments.md#three-environment-records)从一个排错问题开始。项目已在用 torchvision 和 pytest，导出的文件里却没有它们的固定版本行。要查的首先是清单属于哪一次提交。

## 按提交时间读三份原件

从 [Datawhale 的固定目录](https://github.com/datawhalechina/diy-llm/tree/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems)向前查，三个文件在新路径都只查到同一次[目录改名](https://github.com/datawhalechina/diy-llm/commit/fe95c719eca4750f2970f2fda8c7a20a30b3ce21)。比对改名前父提交的树，三个文件各自与改名后相同。回到旧路径，pyproject.toml 和 uv.lock 各有五个变动版本，其中一次删掉锁文件，requirements.txt 只出现过一次内容变动。[文件标识和导出记录](../manifests/diy-systems-20261226.json)列出逐件摘要。

逐份核读五版项目声明与差异。最早的[系统工程](https://github.com/datawhalechina/diy-llm/tree/bfa899532ba5a1d7fda50939dd99c25182d9f2e4/coursework/Assignment2_System)有本地可编辑基础包、不同平台的 torch 分支和测试配置。[第二版](https://github.com/datawhalechina/diy-llm/tree/ffbe06a8b3d09c76c913a19ee09ba4739b9b7c8f/coursework/Assignment2_System)改为基础包名称，树中没有同目录 uv.lock。后三版同时具备本文要比较的三个文件。下表按提交者时间，日期均为 2026 年，时区为 UTC。

| 版本 | 项目直接依赖 | 按本版锁文件导出的固定版本行 | 文件哈希数 | 同次提交里留存的清单 |
| --- | ---: | ---: | ---: | --- |
| [1 月 22 日 05:45](https://github.com/datawhalechina/diy-llm/tree/8eeca0482994b29854ec330083ef89e652722bb2/coursework/Assignment2_System) | 6 | 82 | 551 | 全 51928 字节相同 |
| [1 月 22 日 06:38](https://github.com/datawhalechina/diy-llm/tree/f7b4729894c611aaa2a62dd9524d78a335d6985e/coursework/Assignment2_System) | 7 | 84 | 633 | 仍是第一行的文件 |
| [1 月 29 日 15:06](https://github.com/datawhalechina/diy-llm/tree/e2600e3dce72edb21af3c7f3c1fdfcc68eeb9b7f/coursework/Assignment2_System) | 8 | 87 | 639 | 仍是第一行的文件 |

每次在新目录只放对应项目声明和锁文件，用 uv 0.9.26 离线冻结导出两遍。三个版本各自的两次结果完全相同。第一版连自动生成的文件头、空格与换行都与清单相同。这里选择的工具能重现这些字节，不能反推原作者当时用的确切工具版本。

- 第一个增量来自 torchvision 的 20 个文件摘要和 Pillow 的 62 个，合计 82。第二个增量来自 pytest、iniconfig 和 pluggy，各 2 个。原有包的固定版本、条件和哈希序列没有变化。原有包的注释可能增加新的依赖方，例如 NumPy 后面又列出了 torchvision。
- 逐个沿导出注释反查锁文件，三次分别核过 107、111、117 条依赖关系。对最终导出，单按标记选择 CPython 时，Windows AMD64、Linux x86_64、Linux aarch64、macOS arm64 分别保留 66、83、67、68 条。Linux x86_64 这组有 15 条 nvidia 开头的包和 Triton。这个数字只回答条件表达式是否成立，未核每台设备的实际可安装性。
- 另查[第二本作业 Notebook](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems/cs336_systems/作业2.ipynb)的源码，按全部单元从 1 编号。第 14、18 格导入 torchvision，第 20、28 格要求运行 pytest。第 4 行的[提交脚本](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems/test_and_make_submission.sh#L4)也使用 pytest。关于那一行的退出状态，见[旧控制流实验](diy-llm-exercise-materials-20261210.md)。

## 同样在第 3 行停下

三份重新导出的清单各配自己的项目声明，再用课程固定提交实际携带的清单配当时的声明。四次均在空目录中仅放这两份文本，限定 pip 25.3 只做离线 dry-run，不读索引、不拉取依赖、不构建隔离环境。四次都返回 1，并明确指出第 3 行的可编辑项目在哈希模式下没有单个文件可核。输入两份文件没有改变。这里没有执行作业源码或完成安装。不能把结果解释成升级工具必定失败，或原作者当时环境里没有这两个包。[pip 哈希模式](https://pip.pypa.io/en/stable/topics/secure-installs/) · [pip 25.3 对可编辑要求的处理](https://github.com/pypa/pip/blob/25.3/src/pip/_internal/operations/prepare.py) · [安装命令选项](https://pip.pypa.io/en/stable/cli/pip_install/)

## 记录范围与复核

这轮把 requirements.txt 的两个文件头、可编辑行、82 个名称和固定版本、所有条件和来源注释逐行读过。759 行里的 551 个哈希参数全部按所属包逐项与锁文件和实际再导出结果核对。没有逐字符人工抄验随机十六进制串，也没有下载这些包来逐件验证。uv.lock 覆盖这里用到的工程声明、依赖关系、包版本与源文件和 wheel 摘要字段。未声称通读锁文件中所有网址或技术注释。本次补[原有练习清单](../reading-audit-20261108/exercise-companions.json)的附件证据，保留当时 partial 记录，未新增独立教程篇数。

[检查程序](diy-systems-20261226.py)使用项目原有冻结目录和 GitHub 接口取得的旧目录记录。原件放在忽略目录中，未引入上游代码、依赖或凭据。固定清单没有顶层 LICENSE 文件，未将其他作业下的声明扩展至这份材料。另用 [uv 0.9.26 的 Windows wheel](https://pypi.org/project/uv/0.9.26/#files)，包内含 Apache 与 MIT 声明，核整包与 uv.exe 两层摘要。工具参数见 [uv export](https://docs.astral.sh/uv/reference/cli/#uv-export)、[锁定和同步](https://docs.astral.sh/uv/concepts/projects/sync/)与[环境标记](https://packaging.pypa.io/en/stable/markers.html)。本次在项目外的缓存目录独立调用，不安装 uv 到系统。

使用 Python 3.13.7、packaging 23.2、pip 25.3。$cache 是项目外含已核 uv wheel 的目录。首次补齐历史文件时使用 GitHub CLI 和参数 `--fetch`。从项目根目录运行 `python -B -I -X utf8 research/reading/diy-systems-20261226.py $cache` 即会离线重放，并逐字节比较已存结果。
