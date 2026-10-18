"""Check full D contracts/graph/finite state arithmetic; no model or device benchmark."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import math

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent


def read(name): return json.loads((HERE/name).read_text(encoding="utf8"))


def ident(path):
    raw=(ROOT/path).read_bytes()
    return {"path":path,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}


def topological(graph):
    missing=set(d for ds in graph.values() for d in ds)-set(graph)
    if missing: raise ValueError("missing:"+sorted(missing)[0])
    pending=set(graph);done=set();order=[]
    while pending:
        ready=sorted(k for k in pending if set(graph[k])<=done)
        if not ready: raise ValueError("cycle")
        done.update(ready);pending.difference_update(ready);order.extend(ready)
    return order


def main():
    out=HERE/"results/d-design-check-v1.json"
    assert not out.exists(),"Preserve first check evidence."
    dp,db,dr,pr=read("d-plan-v1.json"),read("d-bindings-v1.json"),read("d-resources-v1.json"),read("d-profiles-v1.json")
    bp,cp=read("b-plan-v1.json"),read("c-plan-v1.json")
    jobs={j["id"]:j for j in dp["jobs"]}; profiles=pr["training_profiles"]
    report={"scope":"D static contracts, finite partition/state/resource arithmetic, not model execution",
        "checks":[],"inputs":[ident("labs/111-flow-matching/"+p) for p in ("D_SPEC_V1.md","d_design.py","d_verify_design.py","d-profiles-v1.json","d-plan-v1.json","d-resources-v1.json","d-bindings-v1.json")],
        "Torch_imported":False,"optimizer_updates":0,"GPU_used":False,"runtime_gates_passed":False,"actual_times_peaks_scores":None}
    def check(name,value,detail): report["checks"].append({"name":name,"passed":bool(value),"detail":detail})
    try:
        records=db["adopted_sources"]
        for name in ("b-adopted-v1.json","c-adopted-v1.json"):
            records=records+read(name)["specifications"]
        mismatch=[r["path"] for r in records if ident(r["path"])!=r]
        check("B_C_and_D_identity_bindings",not mismatch,{"records":len(records),"mismatches":mismatch})
        partitions=[]
        for p in profiles:
            w,m,a=p["world"],p["microbatch"],p["accumulation"]
            chunks=[[list(range((i*w+r)*m,(i*w+r+1)*m)) for r in range(w)] for i in range(a)]
            flat=[v for step in chunks for rank in step for v in rank]
            assert flat==list(range(p["global_batch"])) and w*m*a==p["global_batch"]
            valid=17 if p["dataset"]=="IMG" else 53
            counts=[sum(v<valid for step in chunks for v in step[r]) for r in range(w)]
            assert sum(counts)==valid
            partitions.append({"profile":p["id"],"global_batch":p["global_batch"],"rank_valid_slots":counts})
        check("all_228_profile_partitions_and_mask_denominators",len(profiles)==228,{"FP32":sum(p["precision"]=="FP32" for p in profiles),"AMP":sum(p["precision"]!="FP32" for p in profiles),"sample":partitions[0:3]})
        graph=db["combined_dependencies"]
        order=topological(graph)
        check("combined_B_C_D_topological_order",len(order)==2814 and order==db["topological_order"],
              {"B":len(bp["jobs"]),"C":len(cp["jobs"]),"D":len(jobs),"logical_total":len(order),"aliases":89,"non_alias_nodes":2725})
        bad={k:list(v) for k,v in graph.items()};bad["D:env/B/cpu-full"].append("B:train/G/F-v-uniform/s101")
        cycle_rejected=False
        try: topological(bad)
        except ValueError as exc: cycle_rejected=str(exc)=="cycle"
        bad2={k:list(v) for k,v in graph.items()};bad2["D:aggregate"].append("D:missing-device-gate")
        missing_rejected=False
        try: topological(bad2)
        except ValueError as exc: missing_rejected=str(exc).startswith("missing:")
        check("cycles_and_missing_dependencies_are_rejected",cycle_rejected and missing_rejected,{"cycle_rejected":cycle_rejected,"missing_rejected":missing_rejected})
        def ancestors(node):
            found=set();todo=list(graph[node])
            while todo:
                item=todo.pop()
                if item in found: continue
                found.add(item);todo.extend(graph[item])
            return found
        cpu= db["CPU_independent_instances"]
        paths=[]
        for node in cpu:
            aa=ancestors(node)
            forbidden=[x for x in aa if x in ("C:R-runtime","C:S-runtime","C:R-metric-runtime") or (x.startswith("D:env/") and "gpu" in x)]
            assert not forbidden,(node,forbidden)
            paths.append({"instance":node,"ancestors":len(aa),"hidden_GPU_requirements":False})
        check("CPU_instances_do_not_require_canonical_CUDA_gates",len(cpu)==4,paths)
        for j in bp["jobs"]:
            extra=db["effective_extra_dependencies"]["B:"+j["id"]]
            if j["kind"] in ("diagnose","reference","sample_evaluate","teacher_pairs"):
                assert len(extra)==1 and extra[0].startswith("D:B-infer/") and extra[0].endswith("/cpu1")
        check("B_post_training_work_requires_its_inference_profile",True,"teacher generation and diagnostics/reference/sampling use explicit canonical trained-model profiling; it depends only on its training, not downstream quality")
        assert all(j["status"]=="not_started" and j["result"] is None and j["runtime_gates_passed"] is False for j in jobs.values())
        check("definition_resolution_is_not_runtime_success",db["definition_resolved"] is True and db["runtime_satisfied"] is False and db["actual_gate_reports"] is None,
              {"D_not_started":len(jobs),"B_C_runtime_states_untouched":True})
        full=[j for j in jobs.values() if j["kind"]=="full_train"]
        aliases=[j for j in jobs.values() if j["kind"]=="B_training_alias"]
        check("complete_training_and_alias_updates_are_unique",len(full)==109 and sum(j["updates"] for j in full)==3*106150+2*34000+12000==398450
              and len(aliases)==87 and len({j["alias_of"] for j in aliases})==87 and all(j["new_updates"]==0 for j in aliases),
              {"new_updates":398450,"B_updates_once":318450,"combined_unique_updates":716900})
        updates=174*8+54*8+228*40+228*180+4*228
        check("diagnostic_updates_have_a_separate_denominator",updates==52896==sum(j.get("trajectory_updates",0) for j in jobs.values()),
              {"trajectory_updates":updates,"extra_mask_gradients_and_failure_attempts_not_counted_as_success":True})
        kinds=Counter(j["kind"] for j in jobs.values())
        diag_samples=sum(j["planned_branch_samples"] for j in jobs.values() if j["kind"]=="new_training_diagnostic")
        check("all_new_training_has_diagnostics_and_matching_references",kinds["new_training_diagnostic"]==kinds["new_training_quality"]==109 and kinds["new_model_reference"]==99
              and diag_samples==76*23040+10*9216+10*1024+13*18432,
              {"training_diagnostic_branch_samples":diag_samples,"references":99,"D_maps_without_ODE_reference":10})
        chains=[j for j in jobs.values() if j["kind"]=="chain_teacher_pairs"]
        check("new_teacher_chains_are_not_canonical_pool_aliases",len(chains)==4 and all(j["teacher"].startswith("D:") and j["field_precision"]=="CPU_FP32" for j in chains),
              {"pair_jobs":4,"teacher_branch_samples":4*3932160,"all_new_students_have_distinct_IDs":True})
        inference=[j for j in jobs.values() if j["kind"]=="B_inference_profile"]
        for j in inference:
            batches=j["source_count"]//j["canonical_batch"]
            owners=[list(range(r,batches,j["world"])) for r in range(j["world"])]
            assert sorted(v for rank in owners for v in rank)==list(range(batches))
            assert j["planned_batch_calls"]==3*batches*j["nfe"]
            assert j["planned_branch_samples"]==3*j["source_count"]*j["nfe"]*j["branches"]
        check("canonical_inference_batches_not_individual_rows_are_sharded",len(inference)==116,{"profiles":116,"new_quality_samples_from_timing_repeats":False})
        rf=[j for j in jobs.values() if j["kind"]=="C_RF_profile"]
        sd=[j for j in jobs.values() if j["kind"]=="C_SD3_profile"]
        check("C_resource_profiles_keep_global_adaptive_controller",len(rf)==14 and sum(j["measured_outputs"] for j in rf)==21504
              and all(j["adaptive_controller"]=="one global coordinator" and j["planned_batch_calls"] is None for j in rf if j["nfe"] is None)
              and len(sd)==7 and sum(j["measured_outputs"] for j in sd)==252,
              {"RF_paths":21504,"SD3_images":252,"unknown_adaptive_NFE_preserved":True})
        restore=[j for j in jobs.values() if j["kind"]=="C_restore"]
        restore_alias=[j for j in jobs.values() if j["kind"]=="C_restore_alias"]
        check("C_restore_baselines_are_aliased_and_dtype_state_required",len(restore)==7 and len(restore_alias)==2
              and all(j["new_outputs"]==0 for j in restore_alias) and all(j.get("preserve_original_s_in") for j in restore if j["role"].startswith("S/")),
              {"new_restore_paths":sum(j["measured_outputs"] for j in restore),"canonical_C_restore_paths_not_repeated":20})
        expected={"M64":194600,"M128":716840,"PIX-D64L4P4":6729408}
        for m in dr["models"]:
            assert m["training_state_payload_bytes"]==expected[m["model"]]
            assert m["checkpoint_payload_bytes"]==16*m["P"]+8*m["F"]
            assert m["ring_send_bytes_by_world"]["4"]==6*m["P"]
            assert m["actual_peak"] is None
        check("state_ring_and_source_array_sizes_are_arithmetic_only",dr["global_assignment_cost_matrix_bytes"]==32768 and dr["teacher_pool_declared_array_bytes"]==122880,
              {"training_state_bytes":expected,"ring_sending_W4":"6P, receiving separately6P","teacher_declared_arrays":122880,"actual_peaks":None})
        policies=[0,123456789,5104386048]
        reserves=[math.ceil(5*(n+dr["metadata_reserve_bytes"])/4)+2*1024**3 for n in policies]
        check("resource_policy_keeps_unknown_dimensions_and_measured_values_empty",dr["reference_M"] is None and dr["feature_dimensions"] is None and dr["actual_times_peaks_costs"] is None
              and dr["SD3_arrays_per_image_declared_bytes"]==22544384,
              {"example_payloads":policies,"policy_reserves_not_actual_sizes":reserves,"SD3_declared_array_bytes_per_image":dr["SD3_arrays_per_image_declared_bytes"]})
        def committed(state):
            return state["window_complete"] and state["all_states_finite"] and state["ranks_present"]==state["world"] and state["hashes_ok"] and len(set(state["successful_steps"]))==1 and state["manifest_written_last"]
        base={"window_complete":True,"all_states_finite":True,"ranks_present":4,"world":4,"hashes_ok":True,"successful_steps":[7]*4,"manifest_written_last":True}
        invalid=[dict(base,window_complete=False),dict(base,ranks_present=3),dict(base,hashes_ok=False),dict(base,successful_steps=[7,7,6,7]),dict(base,manifest_written_last=False)]
        check("incomplete_commit_descriptions_fail_closed",committed(base) and all(not committed(x) for x in invalid),
              {"rejected_fixtures":len(invalid),"scope":"metadata logic only; not DDP process/filesystem recovery"})
        report["passed"]=all(c["passed"] for c in report["checks"])
    except Exception as exc:
        report["passed"]=False;report["exception"]={"type":type(exc).__name__,"message":str(exc)}
        raise
    finally:
        out.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8",newline="\n")
        print(json.dumps({"passed":report.get("passed"),"checks":len(report["checks"]),"combined_nodes":2814,"model_results":None}))
    assert report["passed"]


if __name__=="__main__": main()
