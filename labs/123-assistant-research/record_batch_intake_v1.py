"""Record this completed research batch and preserve append/prepend maintenance invariants."""
import subprocess
from common_v1 import LAB, ROOT, identity, new_output, read, require, sha, write


def record():
    output = new_output(LAB / "results/batch-maintenance-v1")
    paths = [ROOT / "HANDOFF.md", ROOT / "research/curriculum-independent-research.md",
             ROOT / "research/implementation-log.md", LAB / "README.md"]
    before = {p:p.read_bytes() for p in paths}
    for path, raw in before.items():
        (output / (path.name + ".before")).write_bytes(raw)
    marker = "下方保留历史迁移记录。".encode()
    history = before[paths[0]].split(marker,1)[1]
    require(len(history) == 12558 and sha(history) == "1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2", "history before differs")
    handoff = """
> **最新续作定位（1709批处理/两次尝试/显式评审）**：2026-10-21，Goal active，父b3351e3e。Lab123 run-rank、原operation恢复、每job最多两次、机械通过请求保存/重开、显式评审与全936分母收集已接。18项主控制+8项新边界通过；独立SQL/OS/版本/账目审计通过。见reading/assistant-research-batch-intake-v1.md、assistant-research-batch-acceptance-v1.json、BATCH-AND-REVIEW-V1.md。正式仍262+7。
>
> **当前源版本与失败保留**：当前research-plan-v4/plan.json（schema-v2），936科学条件与v1不变。batch-v1因相对路径freeze失败、0执行；修后batch-v2的18项通过。首双rank batch-extensions-v1遇bootstrap零等待争用，一方退出、一方完成，原件留存。bootstrap改最多5秒等待/其他rank元数据在所属锁下读，v4源的extensions-v2八项通过，两rank实际时段重叠。v2/v3计划及各源快照保留，未假称全部26项同版重跑。
>
> **实际结果**：主作者批4job/6次尝试，accepted2/failed2/not_attempted932；另1预热、失败并行的1预热、修后2预热。合计8工作库、10attempt/实际作者启动、7authored run/result、6候选、2未审note、2unsupported review；14个内外层Job均当前OS确认终止，无待poll。错误900克为作者控制，不是模型输出。0新分词/真实模型入口/前向/权重/ASR/训练/GPU，原矩阵不重跑。
>
> **直接下一步**：完整CPU至多GPU实验/资源指南、统一时段及prepare/save测量缺口的明确处理、综合研究报告；若补执行字段需新源freeze/新输出，保留v1–v4与失败目录。接着1709完整八节正文/题解/交互/读者包/正式站验证，再1710及其他家族/原文/Datawhale/全书公开。不要重复旧矩阵/缺权重入口或把作者质量当模型成绩。
>
> **已知边界**：Windows后端；多GPU模型/切分与POSIX未实测或实现；无全机GPU排他锁/全局吞吐窗，collector吞吐null。rank总时段含初始化保存，但二者未独立CPU内存采样。默认note未审不随review自动改；本版显式review一次，修订走原revision接口。无新网页/论文/Datawhale信用、代理/云费/公开站/build/browser。B听核沿用，TTS/词时间及Inter大chunk待总审。持续私有提交push。
>

""".encode("utf-8")
    first, rest = before[paths[0]].split(b"\n",1)
    paths[0].write_bytes(first+b"\n"+handoff+rest)
    prefix = """
> **1709批处理进展**：2026-10-21，父b3351e3e。run-rank/每job最多两次/原回执恢复/请求保存重开/显式语义评审/完整936收集实现。18主控制+8新边界与独立OS-SQL-账目审计通过；相对路径失败和首并行bootstrap争用原件保留。当前plan-v4源、936科学条件不变。8作者工作库/10次尝试/14内外Job已终止，0模型前向或GPU。见reading/assistant-research-batch-intake-v1.md。直接完整CPU多GPU资源指南/报告/1709八节题解互动包/正式站；仍262+7，其余全目标继续。

""".encode("utf-8")
    first, rest = before[paths[1]].split(b"\n",1)
    paths[1].write_bytes(first+b"\n"+prefix+rest)
    log = """
## 2026-10-21 — 1709 rank批处理、两次尝试、保存重开与显式评审

父b3351e3e，Goal active。新增batch_common/run_rank/collect_batch/review_job/freeze_batch_plan及有限作者进程探针；实际模型路径仍controlled+旧CLI，源码版本冻结v2-v4，936条件与原v1不变。每rank写锁、每job独立库、固定操作回执、保留失败成本、默认保存unreviewed、明确评审与全分母已接。

7df451 freeze相对路径失败，7da2df batch-v1无计划失败/0执行，源保留；35b9be修绝对路径并freezev2。104d11/7d0ef4 batch-v2十八检查通过：4主作者job6真实进程尝试、另1预热；两次耗尽无3、重复无执行/DB变更、保存重开、unsupported保留原未审快照、busy184行仍占分母、来源/额外目录拒绝。主汇总accepted2/failed2/not_attempted932。

补评审覆盖预校验与预热质量禁计，771372 freezev3。065a10/ba3673首双rank失败，5ebeae证实bootstrap零等待锁争用，另一方完成1预热；失败与源留extensions-v1。改bootstrap至多5秒等待，rank锁仍非阻塞，job元数据在所属rank锁下核，14f11b freezev4。a4e513/3971b6新extensions-v2八项通过，两实际rank拥有者时段重叠，2独立作者预热；无GPU。

76c2c1独立OS/SQL/blob/版本/936集合/账目audit0：8库10attempt7authoredrun/result6candidate2note2review，14个内外层Job当前确认已死。主6attempt墙钟合10.099553900秒/CPU用户3.25内核1.484375/最大JobMemory56958976B；修后双rank内层2attempt合5.916526300秒。外层/内层资源不重复加；均非模型性能。当前26项是v2十八+v4八，不虚称同版全跑。

零新模型入口/分词/前向/权重/ASR/训练/GPU/下载/代理/云费/公开站，无build/browser；旧80源/矩阵保持。正式262+7，B既有听核不重问，无新增论文/Datawhale阅读。报告BATCH-AND-REVIEW-V1和reading/assistant-research-batch-intake-v1落盘。下一步完整CPU多GPU资源指南/测量边界/综合报告、完整1709八节题解互动包正式站，再其余全目标。Goal active，首LF/历史固定/课程前置/日志append验证后持续私有push。

""".encode("utf-8")
    paths[2].write_bytes(before[paths[2]] + log.rstrip(b"\n") + b"\n")
    old = "制作仍在进行：下一阶段接rank批处理、每任务最多两次尝试、完整失败/资源汇总和显式语义评审，再做CPU至多GPU完整指南、综合报告、完整1709、互动与读者包。当前受控执行后端仅支持Windows，其他系统不静默降级为无保护运行。正式网站尚未新增本章。".encode()
    new = "批处理、每job最多两次尝试、保存重开、明确语义评审和全936清单收集已实现。18主控制+8新边界与独立OS/SQL/账目审计通过；首次相对路径错误、首双rank初始化锁争用及各源码版本保留。当前使用research-plan-v4/plan.json，936科学条件未改；详见[批处理与评审报告](BATCH-AND-REVIEW-V1.md)。作者控制不能计为模型成绩。\n\n制作仍在进行：下一阶段完成CPU至多GPU完整指南、资源测量边界、综合报告、完整1709、互动与读者包。当前后端仅支持Windows；尚无全机GPU排他锁/统一吞吐窗，准备与保存未独立CPU/内存采样。正式网站尚未新增本章。".encode()
    require(before[paths[3]].count(old) == 1, "README current paragraph not unique")
    paths[3].write_bytes(before[paths[3]].replace(old,new))
    require(paths[0].read_bytes().split(marker,1)[1] == history, "history modified")
    require(paths[0].read_bytes().split(b"\n",1)[0] == before[paths[0]].split(b"\n",1)[0], "first line")
    require(paths[1].read_bytes().endswith(before[paths[1]].split(b"\n",1)[1]), "curriculum suffix")
    require(paths[2].read_bytes().startswith(before[paths[2]]), "log append")
    write(output / "invariants.json", dict(history_bytes=len(history), history_sha256=sha(history),
          first_LF_prepend=True, curriculum_prepend=True, implementation_append=True,
          before=[dict(path=p.relative_to(ROOT).as_posix(), sha256=sha(raw), bytes=len(raw)) for p,raw in before.items()]))
    write(output / "freeze-failure-v1.json", dict(tool_chunk="7df451", exit_code=1,
          cause="identity(relative parent).relative_to(absolute ROOT) raised ValueError before output creation",
          subsequent_probe="results/batch-v1/report.json", actual_tasks_executed=0,
          fix="Path(parent).resolve() before identity", original_source="results/batch-v1/sources/freeze_batch_plan_v1.py"))
    parent = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    audit = read(LAB / "results/batch-audit-v1/report.json")
    require(audit["passed"], "audit failed")
    changed = subprocess.check_output(["git","diff","--name-only","-z"],cwd=ROOT).decode().split("\0")
    require({p for p in changed if p} == {p.relative_to(ROOT).as_posix() for p in paths}, "unintended prior file changes")
    new_paths = subprocess.check_output(["git","ls-files","--others","--exclude-standard","-z"],cwd=ROOT).decode().split("\0")
    selected = sorted({p for p in new_paths+changed if p})
    require(all(p.startswith("labs/123-assistant-research/") or p in {x.relative_to(ROOT).as_posix() for x in paths}
                or p == "research/reading/assistant-research-batch-intake-v1.md" for p in selected), "unexpected new scope")
    record = dict(schema="assistant-research-batch-acceptance-v1", date="2026-10-21", parent_commit=parent,
          stage_status="progress: batch, bounded retries, explicit review, collector implemented; complete 1709 still pending",
          goal_status="active", formal_content_pages=262, navigation_pages=7,
          main_controls_passed=18, extension_controls_passed=8, all26_same_version_rerun=False,
          current_plan=identity(LAB / "research-plan-v4/plan.json"), planned_jobs=936, planned_measured=900,
          formal_model_jobs_executed_this_batch=0, actual_model_forward_calls=0, weights_loaded=False,
          extra_processor_inputs=0, ASR_calls=0, training_updates=0, actual_GPU_operations=0,
          authored_attempt_launches=10, authored_rank_owner_launches=4, all14_OS_confirmed_terminal=True,
          workspaces=8, aggregate_record_counts=audit["aggregate_record_counts"],
          source_version_failures_preserved=["results/batch-v1", "results/batch-extensions-v1"],
          independent_program_audit=identity(LAB / "results/batch-audit-v1/report.json"), independent_agent_used=False,
          limits=["Windows only", "no GPU exclusivity or global throughput clock", "prepare/save CPU and memory not separately sampled",
                  "one explicit review per candidate in batch interface", "no full model matrix results"],
          next="complete CPU through multi-GPU resource guide and integrated report, then full 1709 chapter/exercises/interaction/package/site acceptance; remaining full goal continues",
          invariants=read(output / "invariants.json"), no_publication=True, no_new_research_reading_credit=True,
          files=[identity(ROOT / p) for p in selected])
    write(ROOT / "research/assistant-research-batch-acceptance-v1.json", record)
    print(canonical_summary(record))


def canonical_summary(record):
    import json
    return json.dumps(dict(files=len(record["files"]), bytes=sum(f["bytes"] for f in record["files"]),
                           history_sha256=record["invariants"]["history_sha256"], goal_status=record["goal_status"]), ensure_ascii=False)


if __name__ == "__main__":
    record()
