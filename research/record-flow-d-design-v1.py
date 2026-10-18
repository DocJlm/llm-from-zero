"""Record completed D design definitions without promoting any model/runtime gate."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def ident(path):
    raw=(ROOT/path).read_bytes()
    return {"path":path,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}


def read(path): return json.loads((ROOT/path).read_text(encoding="utf8"))


def new_json(path,value):
    p=ROOT/path;assert not p.exists()
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8",newline="\n")


def prepend(path,text):
    p=ROOT/path;raw=p.read_bytes();cut=raw.index(b"\n")+1
    p.write_bytes(raw[:cut]+("\n"+text+"\n").encode("utf8")+raw[cut:])


def main():
    receipt="research/flow-d-design-acceptance-v1.json";assert not (ROOT/receipt).exists()
    parent=subprocess.check_output(["git","rev-parse","HEAD"]).decode().strip()
    prior_path="research/flow-c-design-acceptance-v1.json";prior=read(prior_path)
    assert ident(prior["candidate"]["path"])==prior["candidate"]
    mech=read("labs/111-flow-matching/results/d-mechanisms-v1/report.json")
    design=read("labs/111-flow-matching/results/d-design-check-v1.json")
    assert mech["passed"] and design["passed"]
    marker="下方保留历史迁移记录。".encode("utf8")
    history=(ROOT/"HANDOFF.md").read_bytes().split(marker,1)[1]
    assert {"bytes":len(history),"sha256":hashlib.sha256(history).hexdigest()}==prior["handoff_history"]
    adopted=["D_SPEC_V1.md","D_NUMERIC_DETAILS_V1.md","d-profiles-v1.json","d-plan-v1.json","d-resources-v1.json","d-resource-addendum-v1.json","d-bindings-v1.json"]
    new_json("labs/111-flow-matching/d-adopted-v1.json",{
        "status":"complete_D_design_definitions_not_model_execution", "specifications":[ident("labs/111-flow-matching/"+p) for p in adopted],
        "evidence":[ident("labs/111-flow-matching/results/"+p) for p in ("d-mechanisms-v1/report.json","d-design-check-v1.json","d-unverified-draft-revision-v1.json")],
        "precedence":"D numeric/resource addendum distinguishes native and fullFP32 port; immutable B/C use effective dependencies in d-bindings",
        "definition_resolved":True,"runtime_satisfied":False,"D_jobs":1390,"combined_logical_nodes":2814,
        "runtime_completion_roots":["B:aggregate/B-v1","C:aggregate/C","D:aggregate"],
        "all_model_runtime_results":None,"no_default_full_training_or_generation":True})
    oldledger=read("research/reading/multimodal-dit-d-resources-v1-ledger.json")
    new_json("research/reading/multimodal-flow-d-resources-v1-ledger.json",{
        "created_at":datetime.now(timezone.utc).isoformat(),"parent":parent,"scope":"reused fixed-version source context and targeted official doc checks, not new whole-source reading",
        "reused_project_sources":[ident(p) for p in ("research/reading/multimodal-dit-d-resources-v1.md","research/reading/multimodal-dit-d-resources-v1-ledger.json","labs/110-diffusion-transformer/D_SPEC_V1.md","labs/110-diffusion-transformer/D_NUMERIC_DETAILS_V1.md")],
        "prior_cached_doc_identities":[x["cached_source_reused"] for x in oldledger["adopted_docs"]],
        "current_targeted_docs":[
            {"url":"https://docs.pytorch.org/docs/2.9/notes/amp_examples.html#gradient-accumulation","tools":["turn844view0"],"scope":"accumulation/unscale/step/update",
             "observation":"same effective global batch uses fixed scale; only final synchronized gradient can be unscaled/clipped; successful-step clock separate from retry"},
            {"url":"https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html","tools":["turn845view0","turn845view1"],"scope":"rank averaging and no_sync",
             "observation":"weighted per-sample loss uses W/B or W/valid-count, never sum of time weights; no_sync includes forward"},
            {"url":"https://docs.pytorch.org/docs/2.9/notes/cuda.html","tools":["turn845view2"],"scope":"fp32_precision and old/new API boundary",
             "observation":"B new2.9 API and historical/SD3 C legacy control in separate role processes; no mix"}],
        "Context7":"selected /pytorch/pytorch/v2.9.1; AMP referenced tag, DDP snippets referenced main; fixed2.9 official docs used for adopted DDP claims",
        "checkpoint_doc":"same-version constraints reused from existing Lab110 reading; not new full-page reading",
        "whole_source_or_HTML_read":False,"new_paper_pages":0,"new_Datawhale_credit":False,
        "mechanisms":{"tool":"16bbc2","readback":"194df7","checks":4,"real_autograd_affine_only":True,"DDP_executed":False,
                      "toy_checkpoint_saved_loaded":True,"fake_core_calls":10,"real_CUDA_autocast_verified":False,
                      "warning":"requires_grad tensor to scalar warning during recorded loss comparison; retained, no repeat to hide warning"},
        "generation":{"initial_failure":"6fcb10 TypeError duplicate name argument; no design JSON written yet","first_success":"12d422","draft_revision":"519706 before first design check"},
        "static_check":{"tool":"06e9fe","readback":"4d468c","checks":17,"combined_nodes":2814,"runtime_proof":False},
        "resource_addendum":{"tool":"78eb72","readback":"bbb072","native_declared_arrays":22544384,"FP32_port_declared_arrays":23068672,"actual_peak":None},
        "note":ident("research/reading/multimodal-flow-d-resources-v1.md")})
    new_json("research/reading/multimodal-flow-d-author-review-v1.json",{
        "review_type":"author_full_spec_review_not_independent","tools":["1b7acd","b72050","bbb072"],
        "adopted":ident("labs/111-flow-matching/d-adopted-v1.json"),
        "main_findings":["global64 assignment before rank split","weighted loss denominator not weight sum","canonical whole-batch adaptive controller",
                         "CPU instances cannot inherit hidden CUDA prerequisites","save original s_in dtype on SD3 resume","native-vs-FP32-port payload differs",
                         "post-training B work needs inference profile without reverse cycle","87B train and2C restore aliases avoid duplicate execution"],
        "actual_tests":21,"toy_not_model_or_GPU_verification":True,"candidate_unchanged":True,"new_independent_agent":False,
        "pending":["Lab111 reader-facing A entry and route narrative","1615 sections7-8/six answers/widgets/formal validation","remaining whole book goal"]})
    p=ROOT/"labs/111-flow-matching/README.md";raw=p.read_bytes()
    changes={
        "D设计、完整教学入口、模型训练与正式网页仍未完成。":"D执行与资源设计已冻结；完整教学入口、模型训练与正式网页仍未完成。",
        "D及实际前向/梯度/恢复门槛尚待":"实际前向/梯度/恢复门槛尚待，D定义见下文",
        "所有175项仍not_started/null，D资源档案尚未完成":"所有175项仍not_started/null，D资源档案定义已补齐、实际门槛未通过",
        "| D | CPU、单卡、多卡怎样保持训练目标与计量一致 | 全局批/累积、恢复、样本ID、求解器NFE与资源完整设计尚待 |":"| D | CPU、单卡、多卡怎样保持训练目标与计量一致 | 228训练配置/1390逻辑作业，联合2814节点定义闭合；21项有限检查通过，真实设备/模型门槛均未执行 |",
        "完整设计将明确已执行与未执行项，而不是用未训练模型编造质量曲线。":"完整设计已区分有限检查与未运行模型；没有用未训练模型编造质量曲线。"}
    for a,b in changes.items():
        assert raw.count(a.encode())==1,a
        raw=raw.replace(a.encode(),b.encode(),1)
    section="""## D：保留实验含义，再比较设备

采用[d-adopted-v1.json](d-adopted-v1.json)、[D主规格](D_SPEC_V1.md)和[资源细则](D_NUMERIC_DETAILS_V1.md)，配合[228配置](d-profiles-v1.json)、[作业计划](d-plan-v1.json)、[资源算术](d-resources-v1.json)、[FP32移植补充](d-resource-addendum-v1.json)与[B/C有效门槛](d-bindings-v1.json)。原B/C文件保留历史状态，新绑定只补齐定义，runtime仍false。

全局64点指派在分rank前完成；加权损失按全局样本数归约；自适应RF求解器保留一份完整误差控制；SD3恢复保留原s_in的dtype。CPU实例单独核环境和模型，不要求先取得GPU成功标志。87个B训练和2个C恢复作业明确复用；D新增109完整训练的398450更新仅是计划，与B去重后的716900也不是已完成量。

实际证据是[4项机制例子](results/d-mechanisms-v1/report.json)和[17项设计校验](results/d-design-check-v1.json)。前者有真实CPU仿射autograd和无参数ODE替身checkpoint，后者是完整联合图与有限算术/状态检查；无DDP、optimizer更新、真实模型或GPU计量。22544384/23068672B只是两种SD3保存策略的每图数组载荷，不是实际显存。全部1390个D逻辑作业保持not_started/null。

下一步把A/B/C/D写成完整的读者操作入口，完成1615第7—8节、练习解答与交互，再做正式网页验收。来源与作者复读范围见[D研究记录](../../research/reading/multimodal-flow-d-resources-v1.md)。阅读既有报告不必重跑已完成检查。

"""
    anchor="## 当前计划与未完成项".encode();assert raw.count(anchor)==1
    p.write_bytes(raw.replace(anchor,section.encode()+anchor,1))
    progress="> 2026-10-18 Lab111 D：完整CPU/累积/多GPU/AMP/恢复与资源定义冻结，228配置/1390逻辑作业；B/C/D联合2814节点无环（89别名不重复）。4机制+17设计有限检查通过，无真实模型/optimizer/DDP/GPU；runtimefalse。新增109训练398450更新仅计划，与B去重716900。接收flow-d-design-acceptance-v1.json；下一步A读者入口、第7—8节、六答案/交互/正式1615。候选86954B与239+7保持。\n>\n"
    prepend("research/curriculum-multimodal.md",progress)
    prepend("research/reading/multimodal-flow-intake-v1.md",progress)
    handoff=f"""> **最新续作定位（2026-10-18，Lab111 D完整设计）**：Goal active。父{parent}，27b654本轮开始洁净；上一轮与本轮均progress。接收research/flow-d-design-acceptance-v1.json；bbb072核PRIVATE。完整首版未完成，继续私有备份。
>
> **下一步直接1615后两节与读者入口**：读labs/111-flow-matching/README.md、d-adopted-v1.json及research/reading/multimodal-flow-d-resources-v1.md。B/C/D设计已齐，runtime仍false；把A真实41项+原失败及完整路线写成读者操作入口，结合已读FM/RF/SD3原表和C评测说明写第7—8节，再六份答案、交互、作者全章复读、正式静态/构建/整页验收。不要默认启动训练/权重或图集下载/完整生成/云GPU。Guide未读60页、Multisample仍仅摘要、Datawhale缺口保持；采用新来源时按实际范围阅读。
>
> **D冻结**：D_SPEC_V1.md21782B/SHA c56701a628719c7d03a9fb0d93064ab61f125417ce2022c761df7cda15d61947，另D_NUMERIC_DETAILS/d-resource-addendum解释native22544384与全FP32port23068672B/图只是保存载荷。228训练配置174FP32+54AMP，1390D作业；联合B1249+C175+D1390=2814节点，89别名后2725非别名。87B训练/2C恢复不重复；109新完整训练398450计划更新，B/D去重716900，另52896诊断轨迹更新。全not_started/null，definition_resolved true不等于runtime通过。
>
> **有限证据**：16bbc2四机制通过，194df7全读：64点全局vs四局部指派97.7718/140.2666；53有效槽仿射梯度误差2.22e-15/1.78e-15，无DDP；保存s_in的无参数ODE恢复逐位相同，重建差1.32e-5，10次fake core。保留requires_grad转scalar日志warning。6fcb10生成器参数同名TypeError在JSON写入前失败，12d422修正首次生成；519706首轮检查前修订草案门槛/热身并留身份。06e9fe设计17项通过、4d468c全读；1b7acd/b72050全文作者复读、bbb072读资源补充。旧A/B/C检查和报告未重跑/未覆盖。
>
> D要点：全批64指派再切rank，W/样本分母而非权重和；每个成功窗一次unscale，EMA只随成功；RF自适应一份完整batch控制器；SD3原s_in及dtype必须恢复，process_out一次；CPU实例无隐藏GPU祖先，bootstrap/训练后profile分开无循环。实际模型峰值/M/d/k/秒数/成本均未知，预留政策不当测量。运行时总完成应同时看B/C/D三个aggregate根。
>
> **保持**：候选六节96小节86954B/SHA02ef45601b7b647046675f9c9267a43a4cf8d067a482f23a7d2ed0dae4d11c34不改；正式1615仍不存在，239内容+7导航。本轮无网页build/browser/新代理/新Datawhale/新论文页信用。旧Lab与A41+失败/B27/C20证据保持。检索session24567已d29945 exit0，当前无活会话待poll。历史后缀12558B固定；全书完成验收后才公开仓库/Pages。
>
"""
    prepend("HANDOFF.md",handoff)
    p=ROOT/"HANDOFF.md";before,hist=p.read_bytes().split(marker,1)
    before=before.replace("最新续作定位（2026-10-18，Lab111 C来源与完整设计）".encode(),"此前续作定位（2026-10-18，Lab111 C来源与完整设计）".encode(),1)
    p.write_bytes(before+marker+hist);assert hist==history
    original_log=subprocess.check_output(["git","show",parent+":research/implementation-log.md"])
    entry=f"""

## 2026-10-18：Lab111 D完整执行/资源/恢复定义

父{parent}，27b654核洁净；上一轮与本轮均progress。复用Lab110 D/PyTorch既有固定阅读，Context7 AMP tag与DDP main引用分开，以turn844/845官方2.9局部条款核DDP平均/no_sync、AMP累积/unscale与新旧精度接口。没有新增整库/全文或Datawhale信用。

16bbc2新机制4项通过，194df7全部读回：64全局指派对四局部配对成本97.7718/140.2666；六参数FP64仿射加权残差/速度及53有效槽归约梯度核对；无参数SD3包装器save/load保留s_in可逐位恢复，误建dtype差1.32e-5。只CPU真实autograd/小checkpoint、10次替身core，无optimizer/DDP/GPU/学习模型；保留scalar日志warning。旧检查不重跑。

6fcb10生成器同名参数TypeError在JSON写入前失败，修后12d422首次生成；519706在首轮检查前补B训练后推理门槛与RF热身，草案前后身份保留。最终06e9fe静态17项通过，4d468c全读：228配置、1390D逻辑作业、2814联合DAG、CPU独立实例、别名/完整更新/诊断分母/资源/提交反例均核。所有runtimefalse、结果null。109新完整训练398450计划更新，B/D去重716900，诊断52896；不把预留或参数算术当峰值。d-adopted共同绑定主规格、资源补充及定义图。

1b7acd/b72050全文作者复读15节，无独立代理；78eb72和bbb072核native/FP32 port每图数组22544384/23068672B的适用范围。接收flow-d-design-acceptance-v1.json。下一步A读者入口与1615第7—8节、六答案/交互、正式静态/构建/浏览器验收。候选86954B/239+7和旧A/B/C/历史失败不改，本轮无前端验证。bbb072确认PRIVATE，继续commit/push，Goal active、整书未公开，所有剩余17方向/家族/原文/Datawhale范围不缩减。
"""
    with (ROOT/"research/implementation-log.md").open("ab") as f:f.write(entry.encode("utf8"))
    assert (ROOT/"research/implementation-log.md").read_bytes().startswith(original_log)
    mutable={"HANDOFF.md","labs/111-flow-matching/README.md","research/curriculum-multimodal.md","research/reading/multimodal-flow-intake-v1.md","research/implementation-log.md"}
    preserved={r["path"]:r for r in prior["prior_bound_files_preserved"]+prior["files"]+[ident(prior_path)] if r["path"] not in mutable}
    for name,r in preserved.items():assert ident(name)==r,name
    changed=subprocess.check_output(["git","diff","--name-only","-z"]).split(b"\0")
    new=subprocess.check_output(["git","ls-files","--others","--exclude-standard","-z"]).split(b"\0")
    files=sorted({p.decode("utf8") for p in changed+new if p})
    assert all(p in mutable or p.startswith(("labs/111-flow-matching/","research/reading/multimodal-flow-d-","research/record-flow-d-")) for p in files)
    new_json(receipt,{"created_at":datetime.now(timezone.utc).isoformat(),"parent":parent,"goal_status":"active",
        "previous_goal_turn_classification":"progress","current_goal_turn_classification":"progress",
        "scope":"complete D execution/resource/restore design and new bounded flow mechanisms",
        "D_adopted":ident("labs/111-flow-matching/d-adopted-v1.json"),"plan_summary":read("labs/111-flow-matching/d-plan-v1.json")["summary"],
        "reading_ledger":ident("research/reading/multimodal-flow-d-resources-v1-ledger.json"),
        "author_review":ident("research/reading/multimodal-flow-d-author-review-v1.json"),"checks":{"mechanisms":4,"static_design":17},
        "model_weight_downloads":0,"learned_model_runs":0,"optimizer_updates":0,"DDP_process_groups":0,"GPU_used":False,
        "affine_autograd_and_toy_checkpoint_executed":True,"parameter_free_core_calls":10,"real_CUDA_autocast_verified":False,
        "candidate":prior["candidate"],"candidate_unchanged":True,"formal1615":False,"site_content_pages":239,"site_navigation_pages":7,
        "site_build_or_browser_rerun":False,"old_passed_checks_rerun":False,"new_independent_review":False,"new_Datawhale_credit":False,
        "private_repo_check_tool":"bbb072","public_release":False,"pending":["A reader-facing route and1615 sections7-8","six complete answers/widgets/formal review","remaining full-book requirements"],
        "handoff_history":prior["handoff_history"],"prior_bound_files_preserved":list(preserved.values()),"files":[ident(p) for p in files],
        "staged_validation":{"expected_files_with_receipt":len(files)+1,"require_index_exact_bytes":True}})
    print(json.dumps({"receipt":receipt,"files_with_receipt":len(files)+1,"prior_preserved":len(preserved),"D_jobs":1390,"runtime_satisfied":False}))


if __name__=="__main__":main()
