# Lab64 候选选择实验

将 ZIP 解压，进入含 run.py 的 lab64-selection 目录。Python 3.10 或更高版本即可，使用标准库。在该目录打开终端，依次运行下列命令。

```shell
python -B run.py --out my-run
python -B verify_saved.py --run-dir my-run --record my-check.json
```

先打开 my-run/report.json 中的 macro_by_k，再到 pools 下寻找同一题在不同候选集合上的 choices。fixture.json 保存三道题的原始候选、手设分数和单独列出的参考答案。复核程序重算有限枚举并核对源文件、检查结果与事件。每次复核和运行使用新路径；如已有同名目录或文件，请给下一次操作换名。

MANIFEST.json 给出本包成员及源仓库参考报告的 SHA-256。程序只在 CPU 上枚举预写的候选。模型和评分器的调用次数属于教学设定。原始实验、历史运行及资料归属见[项目内 Lab64](https://github.com/DocJlm/llm-from-zero/tree/main/labs/64-test-time-selection)。
