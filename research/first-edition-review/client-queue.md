# 六道题怎样累计出三十个任务秒

[第 1311 节](../../docs/zh-cn/course/13-inference-deployment/benchmark.md#queue-area)现有[可复制的复算程序](../../docs/zh-cn/course/13-inference-deployment/benchmark.md#queue-replay)。承接[原 CPU 记录](part13-model-run.json)中的四轮，在原父目录命令旁新增了一步。用刚生成的 `my-cpu-summary.json` 对照六条任务的等待时间，读者无须重新发请求。

## 为什么本地的并发上限不能直接拿来当平均等待数

第一轮从提交前到收尾为 12.053871 秒。五条较晚开始处理的任务在很长时间里同时等候，第一题自己也有一小段本地等待。逐条相加为 30.126970 任务秒。除以六条得到每条的平均等待秒数，除以 12.053871 秒得到这段窗口内等待任务数的时间平均值。这个量可以超过工作线程上限。

[交叉检查](client-queue-data.py)还用了第二种算法。只用每轮自己的偏移量，提交时把等待数加一，工作线程开始处理时减一。同时刻的出入合并后再计下一段。将每段时长乘那一段的等待数，再加总。窗口开始到首次提交、最后一个线程开始处理到轮次结束都在分母内。另按父进程开始调用子进程到调用返回的区间重算重叠数，检查相接区间和零长度区间不会重复计数。

| 轮次 | 等待峰值 | 调用重叠峰值 | 任务秒 | 每题等候秒数 | 平均在等的题数 |
|---|---:|---:|---:|---:|---:|
| R01 | 5 | 1 | 30.127 | 5.021 | 2.499 |
| R02 | 4 | 2 | 18.274 | 3.046 | 2.049 |
| R03 | 4 | 2 | 15.035 | 2.506 | 1.825 |
| R04 | 5 | 1 | 21.464 | 3.577 | 2.163 |

这批记录能复原父进程看到的调用区间。启动开销、网络与收尾都可能占用它。无法据此还原模型服务接收的顺序、每次调度的批次、设备利用率或服务内部排队。四轮重复同六题，不推算稳态容量。

## 使用读者实际拿到的文件

[Python 3.12.4](client-queue-data-3.12.4.json) 与 [3.13.7](client-queue-data-3.13.7.json)分别在临时目录解压[实验包](../../docs/public/labs/inference-experiments/inference-experiments.zip)和[CPU 档案](../../docs/public/labs/inference-cpu-record/inference-cpu-record.zip)。核包哈希、Lab81 两个脚本与计划里冻结的版本、24 份内层结果哈希，逐项比较原汇总和新汇总的任务与轮次。读取原有评分，不重新评分。两次执行正文脚本的输出一致，另各做三次缺失测试，分别去掉一个等待值、一条任务、一个时间窗口，均明确报错。负例只改临时副本。这段入门练习针对给定记录，没有覆盖任意输入文件的校验。

第 1310 节客户端在制作 CPU 档案之后已有[收尾检查修订](part13-network-reread.md)。本次只用原包里的数据重算 Lab81，未调用新旧客户端、发送服务请求、重测模型或租用 GPU。

## 本地页面

[普通构建](client-queue-build.json)输入 `eaeaf36af`，仍有大分块提示。[测试](client-queue-test.json)通过 618 项。[页面复查](client-queue.json)用 320、390 与 1280 宽的模拟视口，分别访问两个小节，核对输出与下载，拦截复制按钮交给剪贴板的文字，不改系统剪贴板。七个正文字号下整页无横向溢出。四行数字均能完整显示，长代码行在代码框内可横滑到末尾。查看了 [320 深色](../../output/playwright/client-queue/waiting-320.png)、[390 浅色](../../output/playwright/client-queue/waiting-390.png)、[1280 浅色](../../output/playwright/client-queue/waiting-1280.png)三张截图。

[全站静态复查](client-queue-render.json)包括 509 个目录页、12,095 处正文区中文内链、2,018 条来源记录、20,030 个公式、9,150 个搜索目标和 148 个 ZIP。核对来源条目的站内展示，未逐一联网核新。[451 条搜索](client-queue-index.json)对照全量与按需查询，新增三条均把指定小节排在第一位。未重跑 428 页浏览器巡检、真机或公网验收。

## 复跑

在项目根目录执行。按项目现有站点依赖运行，第二个终端中的 `$cli` 指向 Playwright CLI 的 JavaScript 入口。同名检查回执会更新。

```powershell
$review = 'research/first-edition-review'
py -3.12-32 -B -X utf8 "$review/client-queue-data.py"
py -3.13 -B -X utf8 "$review/client-queue-data.py"
python -B -X utf8 "$review/search-status-build.py" test client-queue
python -B -X utf8 "$review/search-status-build.py" build client-queue
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
```

在预览就绪后执行以下检查，最后关闭预览。汇总脚本对照本次两个具体 Python 版本的输出，正文复算本身只需一个环境。

```powershell
python -B -X utf8 research/proof-pages-v1/check-production-math.py
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node research/proof-pages-v1/check-search-index.mjs
node --max-old-space-size=6144 research/first-edition-review/split-ties-index.mjs client-queue
python -B -X utf8 research/first-edition-review/client-queue.py $cli
python -B -X utf8 research/first-edition-review/client-queue-render.py
```
