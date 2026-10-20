"""Freeze all expected jobs, source projections and shard ownership without running models."""
import argparse
import hashlib
from pathlib import Path
from common_v1 import (LAB, ROOT, canonical, identity, new_output, read, require, sha, verify_manifest, write)


def build(prepared, retrieval, processor, output):
    prepared, retrieval, processor = map(lambda p: Path(p).resolve(), (prepared, retrieval, processor))
    for folder in (prepared, retrieval, processor):
        verify_manifest(folder)
    protocol = read(LAB / "execution-protocol-v1.json")
    source = read(processor / "report.json")
    settings = source["settings"]
    inputs = {}
    for record in source["records"]:
        require(record["passed"], "failed processor input")
        packet = read(processor / record["path"] / "packet.json")
        if record["family"] == "main_text":
            family = record["policy"]
            prefix = retrieval / family / record["question_id"]
            plan, derivations = read(prefix / "plan.json"), read(prefix / "derivations.json")
        else:
            family = "image-" + record["view"].lower()
            plan, derivations = record["plan"], []
        inputs[record["key"]] = {
            "question_id":record["question_id"], "parent_id":record["question_id"].split("-")[0],
            "family":family, "plan":plan, "derivations":derivations,
            "catalog_sha256":packet["catalog_sha256"],
            "model_input_sha256":sha(canonical(packet["model_input"])),
            "processor_packet_sha256":packet["packet_sha256"],
            "processor_input_tokens":record["input_tokens"],
            "source_packet":identity(processor / record["path"] / "packet.json")}
    require(len(inputs) == 60, "complete input matrix required")
    jobs = []

    def add(profile, rank, role, repeat, key):
        body = dict(profile=profile["id"], rank=rank, role=role, repeat=repeat, input_key=key)
        body["job_id"] = "job-" + sha(canonical(body))[:24]
        item = inputs[key]
        body.update(question_id=item["question_id"], family=item["family"],
                    save_requested=role == "measured" and item["family"] in ("atomic", "adjacent"),
                    settings={**settings, "dtype":profile["dtype"],
                              "device":"cpu" if profile["device_kind"] == "cpu" else "cuda:" + str(rank)})
        jobs.append(body)

    for profile in protocol["profiles"]:
        for rank in range(profile["world_size"]):
            for family in protocol["families"]:
                keys = [k for k, v in inputs.items() if v["family"] == family and v["question_id"] == "P01-direct"]
                require(len(keys) == 1, "warmup case")
                add(profile, rank, "warmup", 0, keys[0])
        for repeat in protocol["measured_repeats"]:
            for key, item in inputs.items():
                rank = int(hashlib.sha256(item["question_id"].encode("utf-8")).hexdigest(), 16) % profile["world_size"]
                add(profile, rank, "measured", repeat, key)
    require(len(jobs) == len({j["job_id"] for j in jobs}) == 936, "job identity/count")
    source_names = ("common_v1.py", "windows_job_v1.py", "process_gate_v1.py", "bounded_process_v1.py",
                    "controlled_model_v1.py", "timed_model_worker_v1.py", "build_research_plan_v1.py", "execution-protocol-v1.json")
    plan = dict(schema="lab123-research-plan-v1", protocol=protocol, inputs=inputs, jobs=jobs,
                bindings={"prepared":identity(prepared / "manifest.json"),
                          "retrieval":identity(retrieval / "manifest.json"), "processor":identity(processor / "manifest.json")},
                execution_sources=[identity(LAB / name) for name in source_names],
                state="planned_not_executed", actual_model_forward_calls=0)
    plan["plan_sha256"] = sha(canonical(plan))
    output = new_output(output)
    write(output / "plan.json", plan)
    profiles = []
    for profile in protocol["profiles"]:
        selected = [j for j in jobs if j["profile"] == profile["id"]]
        profiles.append({"profile":profile["id"], "measured":sum(j["role"] == "measured" for j in selected),
                         "warmup":sum(j["role"] == "warmup" for j in selected),
                         "per_rank_measured":[sum(j["role"] == "measured" and j["rank"] == rank for j in selected)
                                              for rank in range(profile["world_size"])]})
    write(output / "summary.json", {"planned_jobs":936, "measured_jobs":900, "warmup_jobs":36,
          "main_text_measured_jobs":720, "image_measured_jobs":180, "profiles":profiles,
          "actual_model_forward_calls":0, "rank_runner_retry_collector":"not yet implemented in this phase"})
    print(canonical({"jobs":936,"profiles":profiles,"model_forward_calls":0}).decode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("prepared", "retrieval", "processor", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    build(args.prepared, args.retrieval, args.processor, args.output)
