"""Freeze the full flow D execution/resource matrix and acyclic B/C/D bindings; no training."""
from pathlib import Path
import hashlib
import json
import sys
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
TOPO = [("cpu-full", 1, 64, 1, 24, 1), ("cpu-accum", 1, 8, 8, 2, 12), ("cpu2", 2, 8, 4, 2, 6),
        ("gpu1", 1, 16, 4, 3, 8), ("gpu2", 2, 16, 2, 3, 4), ("gpu4", 4, 16, 1, 3, 2)]
AMP = ["M8/F-v-uniform", "M8/F-v-assignment", "M8/P-eps-weighted", "M8/P-data-weighted", "M8/R-v", "M8/D-map",
       "G/F-wide", "IMG/I-v-uniform", "IMG/I-v-cosine"]


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf8"))


def ident(path):
    raw = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    revise_draft = sys.argv[1:] == ["--revise-unverified-draft"]
    assert not sys.argv[1:] or revise_draft
    assert not (HERE / "results/d-design-check-v1.json").exists(), "Do not change a checked protocol."
    assert revise_draft or not (HERE / "d-plan-v1.json").exists()
    old_draft = [ident("labs/111-flow-matching/"+name) for name in ("d-profiles-v1.json","d-resources-v1.json","d-plan-v1.json","d-bindings-v1.json") if (HERE/name).exists()]
    bp, cp = read("b-plan-v1.json"), read("c-plan-v1.json")
    configs = {c["id"]:c for c in bp["configs"]}
    bj = {j["id"]:j for j in bp["jobs"]}
    models = {m["id"]:m for m in read("b-models-v1.json")["models"]}
    profiles, jobs = [], []
    def add(identifier, kind, deps=(), **details):
        jid = "D:"+identifier
        assert all(j["id"] != jid for j in jobs)
        jobs.append({"id": jid, "kind": kind, "dependencies": list(dict.fromkeys(deps)), "status": "not_started",
                     "result": None, "runtime_gates_passed": False, **details})
        return jid
    env = {}
    for role in ["B/"+t[0] for t in TOPO]+["RF/"+t for t in ("cpu1","gpu1","gpu2","gpu4")]+["S/"+t for t in ("native-gpu1","native-gpu2","native-gpu4","cpu-fp32","gpu-fp32")]+["MET/cpu1","MET/gpu1"]:
        env[role] = add("env/"+role, "environment", role=role, capability_results=None, bootstrap_policy="actual schema/lower-bound/free-capacity admission before model loading")
    input_jobs = {t[0]:add("inputs/"+t[0], "input_contract", [env["B/"+t[0]]], world=t[1],
                         checks=["global_counter_and_partition", "global64_assignment_before_scatter", "teacher_pool_IDs", "FP32_time_endpoints", "53_or17_masked_denominator"]) for t in TOPO}
    for c in configs.values():
        for topology,w,mv,av,mi,ai in TOPO:
            m,a = (mi,ai) if c["dataset"] == "IMG" else (mv,av)
            precisions = ["FP32"]+(["BF16","FP16"] if c["id"] in AMP and topology.startswith("gpu") else [])
            for precision in precisions:
                profiles.append({"id": f"{c['id']}/{topology}/{precision}", "config": c["id"], "model": c["model"], "dataset": c["dataset"],
                                 "topology": topology, "world": w, "microbatch": m, "accumulation": a, "global_batch": c["global_batch"],
                                 "precision": precision, "environment": env["B/"+topology], "scaler": precision == "FP16",
                                 "runtime_verified": False})
    assert len(profiles) == 228
    pmap = {p["id"]:p for p in profiles}
    gate = {}
    for p in profiles:
        pid = p["id"]; deps = [p["environment"], input_jobs[p["topology"]]]
        grad = add("gradient/"+pid, "gradient_FP32" if p["precision"] == "FP32" else "gradient_AMP", deps,
                   profile=pid, trajectory_updates=8, extra_masked_gradient_only=True,
                   failure_injection=p["precision"] != "FP32", output_contract="training_diagnostic")
        restore = add("restore-train/"+pid, "training_restore", [grad], profile=pid, trajectory_updates=40,
                      split=[7,13], uninterrupted=20, output_contract="training_restore")
        measure = add("profile-train/"+pid, "training_profile", [restore], profile=pid, repeats=3, warmup_updates=10,
                      measured_updates=50, trajectory_updates=180, input_kind="fresh diagnostic fixtures, not trained-teacher pool",
                      output_contract="resources")
        gate[pid] = [grad,restore,measure]
    def profile_id(cid, topo, precision="FP32"):
        pid = f"{cid}/{topo}/{precision}"
        assert pid in pmap
        return pid
    aliases = []
    for j in bp["jobs"]:
        if j["kind"] == "train":
            aliases.append(add("B-alias/"+j["id"], "B_training_alias", ["B:"+j["id"]], alias_of="B:"+j["id"], new_updates=0,
                               referenced_updates=j["updates"]))
    full = []
    for c in configs.values():
        combos = [(t,"FP32") for t in ("gpu1","gpu2","gpu4")]
        if c["id"] in AMP: combos += [("gpu1","BF16"),("gpu1","FP16")]
        for topology,precision in combos:
            pid = profile_id(c["id"], topology, precision)
            deps = list(gate[pid]); pair = None
            if c["variant"] in ("R-v","D-map"):
                stage = 1 if c["variant"] == "R-v" else 2
                pair = f"B:teacher-pairs/{c['dataset']}/stage{stage}/s101"
                deps.append(pair)
            jid = add("train/"+pid+"/s101", "full_train", deps, config=c["id"], profile=pid, seed=101,
                      updates=c["updates"], teacher_pool=pair, teacher_source="B canonical" if pair else None,
                      output_contract="training")
            full.append(jobs[-1])
    for topology in ("gpu1","gpu4"):
        teacher = f"D:train/M8/F-v-uniform/{topology}/FP32/s101"
        for stage,variant in ((1,"R-v"),(2,"D-map")):
            teacher_cid = "M8/F-v-uniform" if stage == 1 else "M8/R-v"
            pair = add(f"chain-pairs/{topology}/stage{stage}", "chain_teacher_pairs", [teacher]+gate[profile_id(teacher_cid,"cpu-full")],
                       teacher=teacher, source_count=2560, train_pairs=2048, dev_pairs=512, steps=[128,256], nfe_per_source=1536,
                       field_precision="CPU_FP32", planned_batch_calls=61440, planned_branch_samples=3932160,
                       output_contract="teacher_pairs")
            c = configs["M8/"+variant]; pid = profile_id(c["id"],topology)
            jid = add(f"chain-train/{topology}/{variant}/s101", "full_train", gate[pid]+[pair], config=c["id"], profile=pid,
                      seed=101, updates=c["updates"], teacher_pool=pair, teacher_source="new GPU-trained teacher, CPU-FP32 pairing",
                      output_contract="training")
            full.append(jobs[-1]); teacher = jid
    assert len(full) == 109 and sum(j["updates"] for j in full) == 398450
    for j in full:
        c = configs[j["config"]]; prefix=j["id"][2:]
        cpu = gate[profile_id(c["id"],"cpu-full")]
        original_diag = bj[f"diagnose/{c['id']}/s101"]
        diag = add("quality-diagnostic/"+prefix, "new_training_diagnostic", [j["id"]]+cpu, training=j["id"], config=c["id"],
                   teacher_pool=j["teacher_pool"], planned_branch_samples=original_diag["planned_branch_samples"],
                   planned_batch_calls=original_diag["planned_network_calls"], output_contract="model_diagnostic")
        deps = [diag]; image = c["dataset"] == "IMG"
        if c["variant"] != "D-map":
            original = bj[f"reference/{c['id']}/s101"+("/cfg3" if image else "")]
            rid=add("quality-reference/"+prefix, "new_model_reference", [j["id"]]+cpu, training=j["id"], config=c["id"],
                    source_count=original["source_count"], steps=[original["coarse_steps"],original["fine_steps"]],
                    planned_batch_calls=original["planned_network_calls"], planned_branch_samples=original["planned_branch_samples"],
                    interval=c["interval"], cfg=3 if image else None, output_contract="reference")
            deps.append(rid)
        source,batch,branches=(1024,32,2) if image else (5120,64,1)
        nfe=1 if c["variant"] == "D-map" else 16
        add("quality/"+prefix,"new_training_quality",deps,training=j["id"],config=c["id"],source_count=source,
            nfe=nfe,method="direct_map" if nfe==1 else "euler",interval=c["interval"],cfg=3 if image else None,
            planned_batch_calls=source//batch*nfe,planned_branch_samples=source*nfe*branches,output_contract="quality")
    binfer={}
    for c in configs.values():
        for topology,w in (("cpu1",1),("gpu1",1),("gpu2",2),("gpu4",4)):
            envtopo="cpu-full" if topology=="cpu1" else topology
            deps=[f"B:train/{c['id']}/s101",env["B/"+envtopo]]
            if topology != "cpu1": deps.append(binfer[(c["id"],"cpu1")])
            image=c["dataset"]=="IMG"; source,batch,branches=(1024,32,2) if image else (5120,64,1)
            nfe=1 if c["variant"]=="D-map" else 16
            jid=add(f"B-infer/{c['id']}/{topology}","B_inference_profile",deps,config=c["id"],topology=topology,world=w,
                    canonical_batch=batch,source_count=source,repeats=3,nfe=nfe,branches=branches,
                    measured_outputs=3*source,planned_batch_calls=3*source//batch*nfe,planned_branch_samples=3*source*nfe*branches,
                    warmup_batch_calls=10*w,warmup_branch_samples=10*w*batch*branches,output_contract="resources")
            binfer[(c["id"],topology)]=jid

    # Explicit independent instances avoid making CPU branches require the canonical CUDA gate.
    rfboot={}
    for topology in ("cpu1","gpu1","gpu2","gpu4"):
        for checkpoint in ("R1","D2"):
            if topology=="gpu1": rfboot[(topology,checkpoint)]="C:R-forward/"+checkpoint
            else:
                rfboot[(topology,checkpoint)]=add(f"C-instance/RF/{topology}/{checkpoint}","C_gate_instance",[env["RF/"+topology],"C:R-assets"],
                    role="RF/"+topology,checkpoint=checkpoint,source_rules=["R-load","R-forward"],reference_tolerance={"atol":1e-4,"rtol":1e-4},
                    actual_asset_schema=None,output_contract="gate")
    sboot={"native-gpu1":"C:S-model-boundary"}
    for topology in ("native-gpu2","native-gpu4","cpu-fp32","gpu-fp32"):
        sboot[topology]=add("C-instance/S/"+topology,"C_gate_instance",[env["S/"+topology],"C:S-assets"],role="S/"+topology,
                           source_rules=["S-tokenizers","S-model-boundary"],precision_port="fp32" in topology,
                           actual_asset_schema=None,output_contract="gate")
    mboot=add("C-instance/MET/cpu1","C_gate_instance",[env["MET/cpu1"],"C:R-metric-assets"],role="MET/cpu1",
              source_rules=["R-metric-runtime"],actual_asset_schema=None,output_contract="gate")
    cprofiles={}
    for mode,topologies,batch in (("P",("cpu1","gpu1","gpu2","gpu4"),128),("H",("gpu1","gpu2","gpu4"),1024)):
        for checkpoint,nfe in (("R1",None),("D2",1)):
            for topology in topologies:
                name=f"RF-{mode}-{checkpoint}-{topology}"
                jid=add("C-profile/"+name,"C_RF_profile",[rfboot[(topology,checkpoint)],env["RF/"+topology]],
                    name=name,mode=mode,checkpoint=checkpoint,topology=topology,canonical_batch=batch,field_microbatch=16,
                    repeats=3,measured_outputs=3*batch,nfe=nfe,adaptive_controller="one global coordinator" if nfe is None else None,
                    planned_batch_calls=None if nfe is None else 3*batch//16*nfe,
                    planned_branch_samples=None if nfe is None else 3*batch*nfe,
                    call_scope="field microbatch entrances; solver NFE recorded separately",
                    warmup_batch_calls=10*(4 if topology=="gpu4" else (2 if topology=="gpu2" else 1)),
                    warmup_branch_samples=160*(4 if topology=="gpu4" else (2 if topology=="gpu2" else 1)),output_contract="resources")
                cprofiles[name]=jid
    ssettings=[("S-P-native-gpu1","native-gpu1",16,28,False), ("S-P-native-gpu2","native-gpu2",16,28,False),
               ("S-P-native-gpu4","native-gpu4",16,28,False), ("S-P-resident-gpu1","native-gpu1",16,28,True),
               ("S-H-native-gpu1","native-gpu1",16,50,False), ("S-P-cpu-fp32","cpu-fp32",2,4,False),
               ("S-P-gpu-fp32","gpu-fp32",2,4,False)]
    for name,topology,count,steps,resident in ssettings:
        w=4 if topology.endswith("gpu4") else (2 if topology.endswith("gpu2") else 1)
        jid=add("C-profile/"+name,"C_SD3_profile",[sboot[topology],env["S/"+topology]],name=name,topology=topology,world=w,
                source_count=count,repeats=3,steps=steps,branches=2,resident_both_models=resident,
                measured_outputs=3*count,planned_batch_calls=3*count*steps,planned_branch_samples=6*count*steps,
                vae_decode_images=3*count,warmup_batch_calls=10*w,warmup_branch_samples=20*w,
                warmup_decode_calls=10*w,output_contract="resources")
        cprofiles[name]=jid
    metric_profiles={}
    for topology in ("cpu1","gpu1"):
        deps=[mboot] if topology=="cpu1" else ["C:R-metric-runtime",env["MET/gpu1"]]
        metric_profiles[topology]=add("metric-profile/"+topology,"metric_resource_profile",deps,topology=topology,
            generated_N=50000,reference_M=None,feature_dimensions=None,KID_max_block_size=1024,
            synthetic_features_only=True,quality_scores=None,output_contract="resources")
    for cid in ("G/F-wide","IMG/I-v-uniform"):
        for topology in ("gpu1","gpu4"):
            pid=profile_id(cid,topology)
            add("recompute/"+pid,"activation_recompute",gate[pid],profile=pid,trajectory_updates=228,
                use_reentrant=False,preserve_rng_state=True,output_contract="recompute")
    for source in ("R-metric-H/R1/s42","R-metric-P/R1/rk45_tol1e-5/s11"):
        add("KID-equivalence/"+source,"metric_equivalence",["C:"+source,metric_profiles["gpu1"]],same_blocks_and_order=True,
            max_block_size=1024,required="bitwise per-block and final values",output_contract="metric_equivalence")
    for topology in ("cpu1","gpu1","gpu2","gpu4"):
        if topology=="gpu1":
            add("C-restore/RF/"+topology,"C_restore_alias",["C:R-restore"],alias_of="C:R-restore",new_outputs=0)
        else:
            add("C-restore/RF/"+topology,"C_restore",[rfboot[(topology,"R1")],cprofiles["RF-P-R1-"+topology]],
                role="RF/"+topology,slots=8,trajectories_per_slot=2,measured_outputs=16,steps=8,split=[3,5],
                original_global_RNG_required=True,output_contract="inference_restore")
    for topology in sboot:
        if topology=="native-gpu1":
            add("C-restore/S/"+topology,"C_restore_alias",["C:S-restore"],alias_of="C:S-restore",new_outputs=0)
        else:
            name="S-P-"+topology
            add("C-restore/S/"+topology,"C_restore",[sboot[topology],cprofiles[name]],role="S/"+topology,slots=2,
                trajectories_per_slot=2,measured_outputs=4,steps=28,split=[11,17],preserve_original_s_in=True,
                original_sigma_grid_required=True,output_contract="inference_restore")
    add("aggregate","aggregate",[j["id"] for j in jobs],output_contract="aggregate")
    # Effective edges supplement immutable B/C files; bootstrap nodes never require their own post-load profile.
    overlay={}
    for j in bp["jobs"]:
        extra=[]
        if j["kind"]=="train": extra=gate[profile_id(j["config"],"cpu-full")]
        elif j["kind"]=="teacher_pairs":
            tc=bj[j["teacher"]]["config"]
            extra=[binfer[(tc,"cpu1")]]
        elif j["kind"] in ("diagnose","reference","sample_evaluate"):
            extra=[binfer[(j["config"],"cpu1")]]
        elif j["kind"] in ("oracle_reference","oracle_sample_evaluate"):
            extra=[env["B/cpu-full"],input_jobs["cpu-full"]]
        overlay["B:"+j["id"]]=list(extra)
    for j in cp["jobs"]:
        extra=[]; jid=j["id"]
        if jid=="R-runtime": extra=[env["RF/gpu1"]]
        elif jid=="R-metric-runtime": extra=[env["MET/gpu1"]]
        elif jid=="S-runtime": extra=[env["S/native-gpu1"]]
        elif j["kind"].startswith("rf_") and j["kind"] not in ("rf_metrics","rf_diag_compare"):
            mode="H" if j["kind"]=="rf_H_full" else "P"
            representative="D2" if (j.get("method") or "").startswith("euler") else "R1"
            if j["kind"]=="rf_restore": representative="R1"
            extra=[cprofiles[f"RF-{mode}-{representative}-gpu1"]]
        elif j["kind"]=="rf_metrics": extra=[metric_profiles["gpu1"]]
        elif j["kind"] in ("sd3_H","sd3_P","sd3_restore"):
            extra=[cprofiles["S-H-native-gpu1" if j["kind"]=="sd3_H" else "S-P-native-gpu1"]]
        overlay["C:"+jid]=extra
    combined={}
    for prefix,plan in (("B:",bp),("C:",cp)):
        for j in plan["jobs"]:
            combined[prefix+j["id"]]=[prefix+d for d in j["dependencies"]]+overlay[prefix+j["id"]]
    combined.update({j["id"]:j["dependencies"] for j in jobs})
    pending=set(combined); done=set(); order=[]
    while pending:
        ready=sorted(n for n in pending if set(combined[n]) <= done)
        assert ready, sorted(pending)[:8]
        done.update(ready);pending.difference_update(ready);order.extend(ready)
    counts=dict(sorted(Counter(j["kind"] for j in jobs).items()))
    assert len(jobs)==1390, counts
    diag_updates=sum(j.get("trajectory_updates",0) for j in jobs)
    assert diag_updates==52896
    assert len(combined)==2814
    resource_models=[]
    for m in models.values():
        p,f=m["trainable_parameters"],m["fixed_state_values"]
        resource_models.append({"model":m["id"],"P":p,"F":f,"training_state_payload_bytes":20*p+8*f,
            "checkpoint_payload_bytes":16*p+8*f,"FP32_gradient_bytes":4*p,
            "ring_send_bytes_by_world":{str(w):int(2*(w-1)/w*4*p) for w in (1,2,4)},"actual_peak":None})
    resources={"models":resource_models,"global_assignment_cost_matrix_bytes":64*64*8,
        "teacher_pool_declared_array_bytes":2560*(2*8+3*2*4+8),
        "teacher_pool_payload_assumption":"sourceFP64 + inputFP32 + coarseFP32 + fineFP32, each2D; relative_errorFP64",
        "PIX_single_attention_matrix":"microbatch*4*64*64*4 bytes; not full activation memory",
        "RF_full_sampling_arrays":"Ngen*(2*3*32*32*4 + 2*3*32*32) plus metadata/features; initial/final FP32 and two uint8 budgets",
        "RF_features":"4*Ngen*(d_pool+d_logits)+4*M*d_pool plus FP64 casts/covariance/SVD and KID temporaries; dimensions unknown until gate",
        "SD3_arrays_per_image_declared_bytes":(4+2+4+4)*16*128*128+4*3*1024*1024+2*3*1024*1024,
        "SD3_array_assumption":"initial noiseFP32, initial stateFP16, final model-domainFP32, final decoder-domainFP32, RGBFP32 and twoRGBuint8",
        "SD3_published_weight_file_bytes":15761034658,"actual_weight_tensor_bytes":None,"reference_M":None,"feature_dimensions":None,
        "metadata_reserve_bytes":512*1024**2,"disk_policy":"ceil(5*(declared_payload+metadata_reserve)/4)+2GiB; reserve not upper bound",
        "default_wallclock_seconds":3600,"initial_free_RAM_VRAM_fraction_policy":.8,"actual_times_peaks_costs":None}
    summary={"D_jobs":len(jobs),"counts":counts,"training_profiles":len(profiles),"FP32_profiles":174,"AMP_profiles":54,
        "B_training_aliases":len(aliases),"new_full_training_runs":len(full),"new_full_training_updates":398450,
        "B_plus_D_unique_full_training_updates":716900,"diagnostic_trajectory_updates":diag_updates,
        "new_training_diagnostics":counts["new_training_diagnostic"],"new_model_references":counts["new_model_reference"],
        "new_training_quality_jobs":counts["new_training_quality"],"C_bootstrap_instances":counts["C_gate_instance"],
        "C_restore_aliases":2,"C_RF_profile_paths":sum(j.get("measured_outputs",0) for j in jobs if j["kind"]=="C_RF_profile"),
        "C_SD3_profile_images":sum(j.get("measured_outputs",0) for j in jobs if j["kind"]=="C_SD3_profile"),
        "combined_logical_nodes":len(combined),"combined_alias_nodes":89,"unique_non_alias_nodes":len(combined)-89,
        "actual_model_results":None,"optimizer_updates_executed":0,"runtime_gates_passed":False}
    assert summary["C_RF_profile_paths"]==21504 and summary["C_SD3_profile_images"]==252
    bindings={"version":"lab111-D-v1","definition_resolved":True,"runtime_satisfied":False,
        "adopted_sources":[ident("labs/111-flow-matching/"+p) for p in ("b-adopted-v1.json","c-adopted-v1.json","D_SPEC_V1.md")],
        "immutable_B_C_files_changed":False,"effective_extra_dependencies":overlay,"combined_dependencies":combined,
        "topological_order":order,"CPU_independent_instances":[j["id"] for j in jobs if j["kind"]=="C_gate_instance" and "cpu" in j["id"]],
        "B_gate_mapping":"B common D_execution_profile_resources resolved by matching canonical training profile gates; teacher/source artifact gates remain",
        "C_gate_mapping":"bootstrap capacity at environment/instance gates; full sample and metric jobs use post-load resource profiles",
        "actual_gate_reports":None}
    outputs={"d-profiles-v1.json":{"version":"lab111-D-v1","training_profiles":profiles,"AMP_selected_configs":AMP,"environment_roles":env},
             "d-resources-v1.json":resources,"d-plan-v1.json":{"version":"lab111-D-v1","jobs":jobs,"summary":summary},"d-bindings-v1.json":bindings}
    for name,data in outputs.items():
        p=HERE/name;assert revise_draft or not p.exists();p.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8",newline="\n")
    if revise_draft:
        revision = HERE / "results/d-unverified-draft-revision-v1.json"
        assert not revision.exists()
        revision.write_text(json.dumps({"scope":"unverified design draft revision, before first D design check",
            "reason":"post-training B teacher/diagnostic/reference/sample jobs explicitly require canonical inference profile; specify RF warmup",
            "before":old_draft,"after":[ident("labs/111-flow-matching/"+name) for name in outputs],
            "prior_runtime_or_check_reports_changed":False},ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(json.dumps(summary,ensure_ascii=False))


if __name__=="__main__":
    main()
