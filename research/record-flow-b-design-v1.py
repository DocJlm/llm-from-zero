"""Record the first Lab111 B materials/design acceptance without running model jobs."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/111-flow-matching"


def ident(path):
    p = ROOT / path
    b = p.read_bytes()
    return {"path": p.relative_to(ROOT).as_posix(), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))


def new_json(path, value):
    p = ROOT / path
    assert not p.exists(), path
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8", newline="\n")


def prepend_after_title(path, value):
    p = ROOT / path
    raw = p.read_bytes()
    cut = raw.index(b"\n")+1
    p.write_bytes(raw[:cut]+("\n"+value+"\n").encode("utf8")+raw[cut:])


def main():
    receipt = "research/flow-b-design-acceptance-v1.json"
    assert not (ROOT / receipt).exists()
    parent = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    prior_path = "research/flow-section6-acceptance-v1.json"
    prior = read(prior_path)
    material = read("labs/111-flow-matching/results/materials-first-v1/report.json")
    finite = read("labs/111-flow-matching/results/b-design-check-v1.json")
    boundary = read("labs/111-flow-matching/results/b-time-boundary-v1.json")
    plan = read("labs/111-flow-matching/b-plan-v1.json")
    assert material["passed"] and finite["passed"] and boundary["passed"]
    history_marker = "下方保留历史迁移记录。".encode("utf8")
    original_handoff = (ROOT / "HANDOFF.md").read_bytes()
    history = original_handoff.split(history_marker, 1)[1]
    expected_history = {"bytes": 12558, "sha256": "1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2"}
    assert {"bytes": len(history), "sha256": hashlib.sha256(history).hexdigest()} == expected_history
    assert ident(prior["candidate"]["path"]) == prior["candidate"]
    adopted_paths = ["B_SPEC_V1.md", "B_NUMERIC_DETAILS_V2.md", "b-inputs-v1.json", "b-models-v1.json", "b-plan-v1.json", "b-contract-v1.json"]
    evidence = ["results/materials-first-v1/report.json", "results/b-design-check-v1.json", "results/b-time-boundary-v1.json",
                "results/visual-v2/report.json", "results/visual-v2/population-report.json"]
    new_json("labs/111-flow-matching/b-adopted-v1.json", {
        "status": "complete_B_design_with_materials_not_model_execution", "specifications": [ident("labs/111-flow-matching/"+p) for p in adopted_paths],
        "precedence": "B_NUMERIC_DETAILS_V2 supplements B_SPEC; numeric v1 is history; D runtime profile still pending",
        "evidence": [ident("labs/111-flow-matching/"+p) for p in evidence], "C_complete": False, "D_complete": False,
        "planned_jobs": len(plan["jobs"]), "runtime_gates_passed": False, "actual_model_results": None})
    new_json("research/reading/multimodal-flow-b-author-review-v1.json", {
        "review_type": "author_review_not_independent", "parent": parent,
        "specification_reads": ["9e7567", "d03f2c", "df35fd", "37f7e8", "5cc5c7", "252c2c", "b305b5"],
        "scope": "B main and numeric specifications, input schema, design generator/contract, bounded result readback; full jobs enumerated by checker",
        "first_material_run": "ce7fbe", "first_material_result_readback": "09f162",
        "design_check": "9471d2", "design_result_readback": "ba451d", "targeted_time_check": "78e70a", "targeted_readback": "b305b5",
        "initial_parse_failure": {"tool": "5c1e3d", "error": "set comprehension closed with parenthesis", "execution_before_fix": False,
                                  "correction": "closing brace fixed before first successful validation; no numeric result overwritten"},
        "visuals": [
            {"file": ident("labs/111-flow-matching/results/visual-v2/oracle-fields-shared-scale.png"), "viewed": True, "view_tool": "functions.exec view_image preceding 5cc5c7", "accepted": True,
             "observation": "three fields share log-density levels and arrow scale; colorbar and arrow key readable; analytic field explicitly labeled"},
            {"file": ident("labs/111-flow-matching/results/visual-v2/populations-all-points.png"), "viewed": True, "view_tool": "functions.exec view_image preceding 252c2c", "accepted": True,
             "observation": "six panels share axes[-4.75,4.75]; all512 points per panel fit; one G target formerly outside[-4,4] now visible"}],
        "historical_visual_limitations": "first field plot had separate auto color ranges; first population plot clipped one G target; retained unchanged",
        "numeric_revision": "v2 only resolves stage-time construction and FP32-boundary comparison; 5110 stage times passed targeted check; other v1 text unchanged except title/status",
        "scipy_documentation": {"official_url": "https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linear_sum_assignment.html",
                                "web_tool": "turn841view0", "web_version": "1.18.0", "runtime_docstring_read": "b305b5", "runtime_version": "1.16.3",
                                "scope": "API page/docstring only, not full algorithm implementation or Multisample paper"},
        "remaining": ["C author checkpoint/data/evaluation protocol", "D resource/AMP/distributed/restore profiles", "model runtime gates", "chapter sections7-8 and formal integration"],
        "new_Datawhale_reading_credit": False, "new_independent_agent": False, "actual_model_results": None})

    p = LAB / "README.md"
    raw = p.read_bytes()
    before = "目前前六节候选正文与A的41项有限核对已完成（11+14+15+1），另保留一次FP64似然分支失败。完整A/B/C/D设计、模型训练与正式网页仍未完成。"
    after = "目前前六节候选正文与A的41项有限核对已完成（11+14+15+1），另保留一次FP64似然分支失败。B原创材料和完整算法设计已冻结，材料10项、设计16项及时间边界1项有限核对通过；C/D设计、完整教学入口、模型训练与正式网页仍未完成。"
    assert raw.count(before.encode()) == 1
    raw = raw.replace(before.encode(), after.encode(), 1)
    oldrow = "| B | 同一原创分布上怎样比较路径、配对、模型误差与求解误差 | 原创材料、划分、模型、预算、评价分母与完整矩阵尚未冻结 |"
    newrow = "| B | 同一原创分布上怎样比较路径、配对、模型误差与求解误差 | 两种连续总体与512张旧原创图输入；29配置/1249作业完整设计冻结，全部not_started/null，运行门槛未通过 |"
    assert raw.count(oldrow.encode()) == 1
    raw = raw.replace(oldrow.encode(), newrow.encode(), 1)
    addition = """## B：先固定比较，再看未来结果

采用入口是[b-adopted-v1.json](b-adopted-v1.json)，同时阅读[B主规格](B_SPEC_V1.md)、[数值细则v2](B_NUMERIC_DETAILS_V2.md)、[输入](b-inputs-v1.json)、[模型布局](b-models-v1.json)与[完整作业计划](b-plan-v1.json)。v1数值细则保留作历史，v2明确FP32端点检查，不改训练矩阵。

二维输入包括平移的非等方差高斯G、八个不等质量的高斯混合M8；训练定义为计数器驱动的连续总体，已存128条training-witness只代表第一种子的头两批。全部材料共23296条记录、42个数组；图像层复用Lab110的512张原创关系图与288/96/128划分，未生成或复用模型权重。

![固定前512条输入的源、线性中点与目标](results/visual-v2/populations-all-points.png)

![独立配对下M8的解析速度场，颜色与箭头共用尺度](results/visual-v2/oracle-fields-shared-scale.png)

29个配置分成全程生成F、内部区间运输P、教师重配对R、一步蒸馏D及三种图像路径。87个训练作业计划318450次成功更新；其余作业分别保存诊断、教师配对、同一模型数值参照、解析参照、采样和汇总。1249是设计作业数，不是完成数。P从p_.02走到p_.98，不能与纯噪声到数据的F混排名；独立配对的解析场也不能替批内指派或学习教师作真值。

实际证据是[材料报告](results/materials-first-v1/report.json)、[16项设计检查](results/b-design-check-v1.json)与[1项时间边界检查](results/b-time-boundary-v1.json)。新检查未实例化网络、执行优化器或全量采样计划。第一版图片/报告和原数值细则保持；修订图避免色阶不一致和一个点落在旧坐标范围外的问题。所有训练与质量结果仍为null，C/D及实际前向/梯度/恢复门槛尚待，阅读现有报告不必重跑脚本。

"""
    anchor = "## 当前计划与未完成项".encode()
    assert raw.count(anchor) == 1
    p.write_bytes(raw.replace(anchor, addition.encode()+anchor, 1))

    progress = "> 2026-10-18 Lab111 B：两种原创二维总体23296记录/42数组，复用Lab110冻结512图；主规格+数值细则v2+29配置/1249作业冻结，87训练共318450计划更新。材料10项、设计16项、FP32边界1项通过，所有模型作业未启动/null/runtimefalse。两张修订示意图已看，原图/报告保留；见`flow-b-design-acceptance-v1.json`。下一步C作者路径与D资源/恢复，再第7—8节/六题/交互/正式验收。原41项A与候选六节不重跑/不改，239+7保持。\n>\n"
    prepend_after_title("research/curriculum-multimodal.md", progress)
    prepend_after_title("research/reading/multimodal-flow-intake-v1.md", progress)
    handoff = f"""> **最新续作定位（2026-10-18，Lab111 B材料与完整设计）**：Goal active。父{parent}。本轮与上一轮均progress；e0cb39接续检查。接收research/flow-b-design-acceptance-v1.json；仓库252c2c确认PRIVATE，完整首版尚未完成。
>
> **下一步直接Lab111 C/D**：先读labs/111-flow-matching/README.md和b-adopted-v1.json，采用B_SPEC_V1.md与B_NUMERIC_DETAILS_V2.md（v1保留历史）；C补作者原实验/权重/数据/评测路径，优先SD3尚未读other_impls/权重卡与许可及真正采用的来源，D补CPU/单卡/多卡、AMP/全局批、精度/恢复/资源门槛。然后第7—8节、六答案/交互/正式1615。无默认训练、权重/数据下载或云GPU费用。不要把计划作业或材料检查当模型结果。
>
> **本轮B**：原创G/M8各11648记录，总23296，42NPY+14IDJSON+2源快照+2初版图=60文件及report；原图保留，visual-v2两张已实际看。10材料检查ce7fbe，设计16项9471d2/ba451d；初次5c1e3d括号SyntaxError无数值执行，修后才通过。FP32端点定点78e70a/b305b5通过5110阶段时间，数值v2只改该段/标题/状态，其余v1不动。新报告全不含训练结果，旧41项A和FP64失败未重跑。
>
> 29配置/87训练/1249总作业，318450计划更新、18940800训练卡。M64 9730参数/9536主要MAC，M128 35842/35456，PIX 334832/15200256；同预算wide1075步。教师12、诊断87、模型reference90、模型采样906、解析reference6/采样60、汇总1。全not_started/null/runtimefalse；D绑定null。独立场不用于OT/reflow真值，P内部运输与F全程分开，失败样本进分母。C/D未完成，不是Goal blocked。
>
> **保持不变**：候选1615六节96小节86954B/SHA02ef45601b7b647046675f9c9267a43a4cf8d067a482f23a7d2ed0dae4d11c34；正式页不存在，239内容+7导航，本轮无build/browser/新代理/新Datawhale通读。此前阅读与1614正式/旧Lab状态见下。SciPy仅官方API页/运行时docstring读，非算法全实现或Multisample原文。所有脚本已终结，无待poll进程。历史后缀12558B不动；持续私有push，全书验收后公开。
>
"""
    prepend_after_title("HANDOFF.md", handoff)
    current = (ROOT / "HANDOFF.md").read_bytes()
    # Disambiguate the old headline, changing only pre-history bytes.
    prefix, suffix = current.split(history_marker, 1)
    prefix = prefix.replace("最新续作定位（2026-10-18，1615前六节）".encode(), "此前续作定位（2026-10-18，1615前六节）".encode(), 1)
    (ROOT / "HANDOFF.md").write_bytes(prefix+history_marker+suffix)
    assert suffix == history

    log = f"""

## 2026-10-18：Lab111 B原创材料、算法矩阵与有限核对

父{parent}，60b3dd开轮洁净，e0cb39恢复未提交本轮新文件；上一轮与本轮均progress。ce7fbe生成G/M8原创连续总体的23296记录、42数组，材料10检查通过；Lab110的512图只复用冻结输入/划分/Scorer身份，不复跑旧检查或声称已有模型。两种MLP与PIX骨干，路径/配对/参数化/时间分布/重配对/蒸馏矩阵29配置、87训练、1249计划作业，318450更新/18940800卡；所有not_started/null/runtimefalse，C/D未完。

9e7567/d03f2c全文主规格、df35fd设计源、37f7e8合同与材料源、5cc5c7输入、252c2c数值v1和b305b5边界差异读回。初次5c1e3d验证脚本括号SyntaxError在执行前失败，修后9471d2首次数值运行16项通过，ba451d全读结果。新混合场score有限差分误差4.91e-9、连续性残差1.63e-8；准确高斯轨迹导数1.69e-10。6点指派穷举720排列最小成本17.9886182864；只是有限例子，不认领全算法实现阅读。SciPy运行1.16.3与官方网页1.18.0分开；b305b5实际读运行docstring。

初版解析图颜色自动范围不同，另存ba451d共享色阶图并实际看；初版G目标有1点超出[-4,4]，80dc2f单独新图以[-4.75,4.75]全显示，实际看图。原源/初版图/报告保持。发现FP32 .02/.98分别舍入至.01999999955/.98000001907，数值v2只细化阶段时间/同精度端点检查；78e70a定点5110阶段通过，b305b5读回，不重跑前16项。采用清单b-adopted-v1.json同时绑定最终主规格/细则/合同/计划和全部证据。

接收flow-b-design-acceptance-v1.json。候选正文和正式1614/旧Lab/41项A及原FP64失败原样，239+7保持；本轮无全量ODE计划/模型/优化器/GPU/新Datawhale/新独立代理/网页构建。下一轮直接C作者路径和D CPU至多GPU/AMP/恢复/资源设计，再第7—8节/六题/交互/正式验收。252c2c确认PRIVATE，持续私有commit/push；不把备份当整书完成，Goal active，最终公开仍在全书验收后。
"""
    with (ROOT / "research/implementation-log.md").open("ab") as stream:
        stream.write(log.encode("utf8"))
    mutable = {"HANDOFF.md", "labs/111-flow-matching/README.md", "research/reading/multimodal-flow-intake-v1.md",
               "research/curriculum-multimodal.md", "research/implementation-log.md"}
    preserved = {item["path"]: item for item in prior["prior_bound_files_preserved"]+prior["files"]+[ident(prior_path)] if item["path"] not in mutable}
    for path, record in preserved.items():
        assert ident(path) == record, path
    # Also ensure previous log bytes are an exact prefix, not only equivalent text.
    original_log = subprocess.check_output(["git", "show", parent+":research/implementation-log.md"], cwd=ROOT)
    assert (ROOT / "research/implementation-log.md").read_bytes().startswith(original_log)
    changed = subprocess.check_output(["git", "diff", "--name-only", "-z"], cwd=ROOT).split(b"\0")
    new = subprocess.check_output(["git", "ls-files", "--others", "--exclude-standard", "-z"], cwd=ROOT).split(b"\0")
    files = sorted({s.decode("utf8") for s in changed+new if s})
    extra = {"research/record-flow-b-design-v1.py", "research/reading/multimodal-flow-b-author-review-v1.json"}
    assert all(p in mutable or p in extra or p.startswith("labs/111-flow-matching/") for p in files), files
    data = {"created_at": datetime.now(timezone.utc).isoformat(), "parent": parent, "goal_status": "active",
            "previous_goal_turn_classification": "progress", "current_goal_turn_classification": "progress",
            "scope": "Lab111 B original materials and complete algorithmic design, bounded math/design checks, reviewed analytic figures",
            "adopted_contract": ident("labs/111-flow-matching/b-adopted-v1.json"), "plan_summary": plan["summary"],
            "completed_checks": {"material": 10, "design": 16, "targeted_time": 1},
            "initial_parse_failure": "5c1e3d retained in log/review; corrected before numeric execution",
            "material_records": 23296, "material_arrays": 42, "reused_original_images": 512,
            "author_review": ident("research/reading/multimodal-flow-b-author-review-v1.json"),
            "candidate": prior["candidate"], "candidate_unchanged": True, "formal1615": False,
            "site_content_pages": 239, "site_navigation_pages": 7, "site_build_or_browser_rerun": False,
            "learned_model_runs": 0, "optimizer_updates": 0, "full_oracle_jobs_executed": 0,
            "old_passed_checks_rerun": False, "new_Datawhale_reading_credit": False, "new_independent_review": False,
            "private_repo_check_tool": "252c2c", "public_release": False,
            "pending": ["C author-source/checkpoint/data/evaluation design", "D CPU/GPU/AMP/distribution/restore/resource contracts and gates",
                        "sections7-8, six answers, interactions and formal1615 review", "remaining full-goal curriculum/families/primary/Datawhale/public acceptance"],
            "handoff_history": expected_history, "prior_bound_files_preserved": list(preserved.values()),
            "files": [ident(p) for p in files], "staged_validation": {"expected_files_with_receipt": len(files)+1, "require_index_exact_bytes": True}}
    new_json(receipt, data)
    print(json.dumps({"receipt": receipt, "files_with_receipt": len(files)+1, "prior_files_preserved": len(preserved),
                      "planned_jobs": len(plan["jobs"]), "learned_model_results": None}, ensure_ascii=False))


if __name__ == "__main__":
    main()
