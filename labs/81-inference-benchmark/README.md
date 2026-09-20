# Lab81：同一组问题，并发 1 和并发 2 怎样比较

这里把六道学习问题各提交四次，比较客户端并发上限 1 和 2。输入、模板、采样和判分要求固定以后，再看哪些等待变短、哪些答案仍然正确。小样本只用来学会记录和解释，不能据此宣布服务的最大容量或可靠 p95。

`run.py` 会发出真实请求；`summary.py` 只读已有结果；`test_benchmark.py` 只处理人工产物与模拟分支。本文提供读者操作步骤，随书没有预填模型成绩。

## 1．先看文件

| 文件 | 用途 |
|---|---|
| `cases.json` | 六道题，每题三个必需点和不能通过的例子 |
| `run.py` | 四轮固定请求，通过 Lab80 CLI 执行，不另写HTTP客户端 |
| `summary.py` | 离线读取24项、人工评分和时钟，写新报告 |
| `test_benchmark.py` | 无模型的人工产物和mock检查 |

三个脚本只用 Python 3.12 标准库。模型服务沿上一章已经准备好的环境，不由这个实验安装或启动。本章也不自动下载模型、访问外部地址、采集 metrics、重试失败请求或清空缓存。

没有服务时，可以先在项目根目录运行下面的离线检查，理解保存和统计约定：

```bash
python3.12 -B -X utf8 -m unittest discover -s labs/81-inference-benchmark -p test_benchmark.py -v
```

测试里的文本和时间是明确标注的人工 fixture。它们不访问 socket，不启动真实子进程/线程池，不计时模型；通过测试不代表真实服务已通过性能验收。

## 2．固定服务，再填写上下文

真实请求只发送到 `127.0.0.1:8000`，服务别名固定 `llm0-qwen3-06b`。继续使用 Lab80 所在的项目版本，确认上一章已有就绪证据，服务仍在运行。四轮之间保持原模型目录、模板、精度、上下文上限、`max-num-seqs` 等服务设置不变。

在项目根目录创建一份新 `context.json`。这是由你填写的记录，runner 不会把它当成已经自动核实的事实。例如：

```json
{
  "service_evidence": "填写上一章服务命令、环境记录和日志的路径",
  "model_evidence": "填写原模型提交与文件校验记录的路径",
  "hardware": "填写实际运行服务的设备信息",
  "service_started_utc": "unknown",
  "cache_history": "填写此前已发过哪些请求；不确定就写unknown",
  "notes": "四轮之间不改服务设置，不自动重启或清缓存"
}
```

程序要求该文件是非空 JSON 对象，保存它的副本及输入文件 SHA。请将示例提示改成真实记录或明确的 unknown。warmup 固定为 0，**没有额外预热请求不等于冷缓存**：之前的请求、编译状态和前面轮次都可能影响后面轮次。

## 3．运行前先读题目和评分要求

打开 `cases.json`。Q01、Q05明确要求计算过程，Q02、Q03明确要求理由。每次只有一条原 system 消息“你是一名中文学习助手。”和一条题目 user 消息，不添加多轮历史。

沿 Lab80 的采样参数：输出上限 128、temperature 0.7、top_p 0.8、top_k 20、min_p 0、presence_penalty 1.5、repetition_penalty 1，关闭 thinking，n=1。没有新增 seed，也不承诺回答逐字相同。

所有请求统一用 Lab80 `--stream`，把模板中的 stream:false 改成 true，并请求 include_usage。每项 `client/request.json` 保存这一覆盖后的实际 payload。不要把流式变化藏进“条件完全没变”一句话里。

四轮顺序固定：

| 轮次 | 条件 | 客户端上限 | 顺序 | 计划数 |
|---|---|---:|---|---:|
| R01 | A | 1 | Q01→Q06 | 6 |
| R02 | B | 2 | Q01→Q06 | 6 |
| R03 | B | 2 | Q01→Q06 | 6 |
| R04 | A | 1 | Q01→Q06 | 6 |

这是两对 AB/BA、总共24个计划尝试。C 限制同时运行的客户端子进程，启动和保存也占名额；不保证始终恰有 C 条活跃 HTTP 生成。固定的是提交顺序，不是服务器到达顺序。实际服务器到达时间没有额外证据时保持未知。

## 4．开始一次全新的尝试

在项目根目录运行：

```bash
python3.12 -B -X utf8 labs/81-inference-benchmark/run.py \
  --out labs/runs/model-benchmark/attempt-01 \
  --environment context.json
```

该命令会发真实请求。`attempt-01` 必须不存在；已有目录就拒绝，不会覆盖旧成绩。程序先写完整24项 plan、六题与准则副本、24行未评 grades、所有 payload，再开始任何请求。

每个子进程使用当前 Python 的 `sys.executable -B -X utf8`，参数列表加 `shell=False`，不经 shell 拼接。复用 Lab80 单请求CLI，每次最多一次 POST，无重试；如果进程或连接建立前失败，24个计划项不等于服务已收到24条请求。

每条 Lab80 的 socket 操作 timeout 为30秒；父进程另设 subprocess 等待 timeout=60秒。**60秒不是精确端到端硬截止**，创建进程、终止和回收仍有开销。HTTP/SSE保活可以使socket操作持续有数据，不能把30秒当作总等待限额。

## 5．结果在哪里

```text
attempt-01/
  plan.json
  environment.json
  cases.json
  grades.json
  run-finish.json
  R01-A-C1/
    round-start.json
    round-finish.json
    Q01/
      payload.json
      launch.json
      stdout.log
      stderr.log
      outer-result.json
      client/                  # 由Lab80自己排他创建
        request.json
        response.body
        response-headers.json
        answer.txt
        result.json
```

其余问题与轮次结构相同。不要提前手建 `client/`，Lab80 要自己创建它。不要编辑原请求、原响应或 outer/inner 结果；人工判分只改 `grades.json`，解释写入评分依据。

`launch.json` 表示本地已准备调用，不证明操作系统实际创建时间或HTTP已送达。outer 保存父层状态、退出码、调用前后时间、inner结果的哈希；inner 保存 Lab80 协议记录。响应头或HTTP状态属于收到响应的证据，不能拿本地ID反推出服务器到达时间。

程序退出0表示各客户端进程正常返回0且有inner产物，不代表人工质量通过。请求失败、超时或产物缺失会非零退出；用户中断记130。缺文件也是结果的一部分，不要为了得到“全绿”删除对应 plan 项。

## 6．超时和 Ctrl+C

一次子进程等待超时后，父层记录 `child_timeout`，保留日志和已写出的文件。客户端的 finally 可能没有执行，所以 answer/result 可以缺失，response.body也可能只有前缀。即使 inner 文件看似完成，外层 timeout 也不进入干净的协议完成集合。

按 Ctrl+C 后，不进入后续轮次，取消未开始的排队任务，活动任务继续受各自既定等待超时约束。终端也可能将中断传给客户端；观察到 `client_interrupted` 就原样保留。不要承诺按键后精确60秒退出，重复强制中断和系统故障也不在完整保存保证之内。

只有明确没有进入的后续轮次才记“未开始”。已经开始的轮次缺少终态，或 submit 附近中断导致启动证据不完整，保守记 `outer_record_missing` / unknown，不冒称没有发出。客户端停止也不证明服务立即回收了KV；若怀疑旧任务仍影响后续结果，可以停止本次尝试，保留它并说明后续另开新尝试的原因。

## 7．人工判分

`grades.json` 提前生成24行。初始每行是：

```json
{
  "task_id": "R01/Q01",
  "review_state": "unreviewed",
  "criteria": [null, null, null],
  "quality_pass": null,
  "reason": "",
  "reviewer": "",
  "reviewed_utc": null
}
```

逐条读原答案，再按 cases 中的三个必需点填 true/false。允许同义表达，不做字符串完全匹配。句数是写作要求，可在 reason 备注轻微偏差；不让标点拆分替代知识判断。

- `pass`：criteria三项全true，quality_pass=true。
- `fail`：quality_pass=false，三个criteria如实填bool。若三点都满足，但答案又附带实质矛盾，可以三项全true而整体fail，必须在reason指出矛盾；不要把已满足的点改假。
- `unscorable`：没有可判的答案，criteria保留三个null，quality_pass=null，写明缺失/取消等原因。
- `unreviewed`：尚未人工检查，保留初始null。

所有已处理的pass/fail/unscorable行都填写非空的reason、reviewer和reviewed_utc。不要替24行复制一份不存在的人工审阅结论。graded只等于pass+fail；unscorable和unreviewed单列。

`completed_length` 是一个完成终态，但答案可能被截断；按内容判断。若确实完整满足问题，可以判pass。`stop` 也可能答错。协议失败的部分文本可记人工观察，即使内容恰巧正确也不进入有效完成答案数。

## 8．离线生成报告

未判分时也可以先看协议结果：

```bash
python3.12 -B -X utf8 labs/81-inference-benchmark/summary.py \
  --run labs/runs/model-benchmark/attempt-01 \
  --out labs/runs/model-benchmark/attempt-01/report-before-grading.json
```

填好 grades 后，给一个新文件名再汇总，例如 `report-after-grading.json`。summary不会发请求、启动子进程或重跑缺失项。输出已存在就拒绝；它不会覆盖原始产物。

报告保留24项及四轮。P是外层正常返回0、inner身份/请求与终态一致，并由Lab80确认 completed_stop/length 的数量；结束标记、模型/响应身份与外层task_id仍需一致。`protocol_not_confirmed_complete=6-P` 包含失败、取消、未启动和未知，不能直接叫“服务器失败数”。

人工质量Q与协议P分开。E=P∩Q。每轮计划分母始终是6：协议完成率P/6、有效通过率E/6；人工条件通过率另列pass/(pass+fail)，同时报告评分覆盖率和unscorable等数量。

有效完成最终值还要求本轮 round-finish 有效、六项终态可以分类、没有待评或无效评分。若不满足，`known_effective_passes` 只是已知下界，带final的值保留null，不能把缺失当0宣告收工。

每轮D从开始提交前，到所有任务收尾、活动子进程回收和终态记录写出之后。失败与超时的等待没有从D里扣掉。协议吞吐=P/D，有效吞吐=E/D；前置输入准备、人工判分和后续summary运行不在D里。中断轮按interrupted展示，不拿它冒充完整同条件对照。

计时字段分清：

| 字段 | 边界 |
|---|---|
| queue_seconds | 提交到worker开始，本地排队 |
| child_outer_seconds | subprocess.run调用前到返回/异常后，含启动与终止开销 |
| task_total_seconds | 提交到日志关闭后、写outer-result前；不含自己的终态JSON写盘 |
| Lab80 client_first_content_seconds | 内部HTTP计时起点到首段非空可见内容 |
| Lab80 client_elapsed_seconds | 同一内部起点到响应与连接关闭后，不含随后结果文件写入与进程退出 |

每个进程只用自己的时间差，不跨进程原始时钟相减。first_content汇总只选**协议完成P内有有限非负记录**的项，给n和缺失原因。inner elapsed也明列样本数。外层各状态的观测时长单列；超时读数不是已完成响应的真实时延。

p50/p95采用R7线性插值，空集合为null。每轮最多6个点，p95受最大几个点影响很大；不平均各轮p95后冒称合并p95。这里省略 pooled统计、token吞吐、TPOT、ITL、曲线和容量外推，先把原始证据、分母和量的含义读清楚。

## 9．读完结果，先问这些问题

1. 是同一批题、同一服务配置、同一种停止策略吗？有没有把更短但没讲完的答案当“更快”？
2. 有效吞吐增加时，质量覆盖率是否完整？失败、取消和unknown在哪里？
3. 本地排队与内部首段时间各变了什么？它们不是同一个等待区间。
4. AB与BA两对的方向一致吗？缓存历史和采样随机性有没有留下无法分辨的影响？

先回答这些，再决定是否值得设计更大样本。不要靠增加漂亮图表来弥补缺失记录。
