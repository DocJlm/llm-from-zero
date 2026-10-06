"""Full-size original passages and module-shadowing development controls.

Every input is saved before execution. Stub token counts are authored protocol
values, not measured tokenization of these artificial strings.
"""

import argparse
import base64
import copy
import json
import os
import tempfile
import traceback
from pathlib import Path

from llm_study_assistant.jsonio import canonical, obj, sha
from llm_study_assistant.resources import data, source_manifest
from llm_study_assistant.runtime import Runtime
from run_network import WirePeer


LAB = Path(__file__).resolve().parents[1]


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def blob(raw):
    return dict(base64=base64.b64encode(raw).decode("ascii"), bytes=len(raw), sha256=sha(raw))


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=False)
    manifest, code_sha = source_manifest(); write(args.out / "code-snapshot.json", manifest)
    results = []
    for name, mode, text_kind, expected_selected in (("B01", "extract", "han", 6), ("B02", "extract", "nul", 5),
                                                      ("B03", "generate", "nul", 5), ("B04", "generate", "shadow", None)):
        peer = None
        result = dict(case_id=name, passed=False, failures=[], model_calls=0)
        old_cwd = Path.cwd()
        with tempfile.TemporaryDirectory(prefix="lab96-boundary-") as temp:
            base = Path(temp).resolve()
            assert base.parent == Path(tempfile.gettempdir()).resolve() and base.name.startswith("lab96-boundary-")
            try:
                with Runtime(base / "workspace", initialize=True) as app:
                    app.create_task(obj("task_create", operation_id="create", task_id="budget-task", title="明确的作者边界输入"))
                    if text_kind != "shadow":
                        prefix = "BUDGET_HAN" if text_kind == "han" else "BUDGET_NUL"
                        text = prefix + ("汉" if text_kind == "han" else "\x01") * (600 - len(prefix))
                        documents = [dict(doc_id=f"budget-{text_kind}-{i}", collection_id="course", title="人工边界文本",
                                          text=text, course_path=None) for i in range(6)]
                        imp = obj("corpus_import", operation_id="boundary-import", expected_index_sha256=app.status()["index_sha256"], documents=documents)
                        write(args.out / (name + "-import.json"), imp)
                        app.import_documents(imp)
                        query = prefix
                    else:
                        query = "保存回执丢失"
                    request = obj("ask", request_id="boundary-request", task_id="budget-task", query=query,
                                  collections=["course"], top_k=6 if text_kind != "shadow" else 3, mode=mode)
                    write(args.out / (name + "-request.json"), request)
                    if mode == "generate":
                        case = copy.deepcopy(json.loads((LAB / "fixtures/network/n01.json").read_bytes()))
                        case["case_id"] = name; case["application_request"] = request
                        if text_kind == "nul":
                            candidate = dict(answer_type="answer", claims=[dict(text="这只是作者给定的协议候选。",
                                                                               citations=[dict(evidence_id="budget-nul-0:r1:c0", quote="BUDGET_NUL")])], follow_up="")
                            response = case["exchanges"][1]["response"]
                            wire_value = json.loads(base64.b64decode(response["entity_original"]["base64"]))
                            wire_value["choices"][0]["message"]["content"] = canonical(candidate).decode("utf-8")
                            entity = canonical(wire_value)
                            headers = [["Content-Type", "application/json; charset=utf-8"], ["Connection", "close"], ["Content-Length", str(len(entity))]]
                            wire = ("HTTP/1.1 200 OK\r\n" + "".join(k + ": " + v + "\r\n" for k, v in headers) + "\r\n").encode("ascii") + entity
                            response.update(headers=headers, entity_original=blob(entity), entity_sent=blob(entity), wire=blob(wire), socket_writes=[blob(wire)])
                        write(args.out / (name + "-authored-wire-input.json"), case)
                        peer = WirePeer(case, LAB / "fixtures/network/n01.json"); peer.app = app; peer.start()
                        profile = data("vllm-profile.example", "GenerationProfile"); profile["port"] = peer.port
                        app.configure_model(obj("model_configure", operation_id="configure", expected_config_sha256=app.status()["config_sha256"], generation_profile=profile))
                    if text_kind == "shadow":
                        shadow = base / "shadow" / "llm_study_assistant"; shadow.mkdir(parents=True)
                        (shadow / "__init__.py").write_text("from pathlib import Path\nPath(__file__).with_name('imported.txt').write_text('wrong module')\nraise RuntimeError('SHADOW_MODULE_IMPORTED')\n", encoding="utf-8")
                        os.chdir(shadow.parent)
                        result["parent_test_cwd"] = str(shadow.parent)
                    view = app.ask_wait(request)
                    result["view"] = view
                    assert view["attempt"]["status"] == "completed", view["attempt"]["stop_reason"]
                    if expected_selected is not None:
                        assert len(view["packet"]["evidence"]) == expected_selected
                    if mode == "extract":
                        assert len(view["draft"]["answer"]["claims"]) == expected_selected
                        for claim, passage in zip(view["draft"]["answer"]["claims"], view["packet"]["evidence"]):
                            assert claim["text"] == passage["text"] == claim["citations"][0]["quote"]
                        assert view["artifacts"][0]["byte_count"] > 16384
                    if text_kind == "nul":
                        assert len(view["packet"]["dropped"]) == 1 and view["packet"]["dropped"][0]["reason"] == "message_bytes"
                    if text_kind == "shadow":
                        assert not (shadow / "imported.txt").exists()
                        result["shadow_imported"] = False
                    with app.store.snapshot() as con:
                        result["workers"] = [app.store.get(con, "metadata", "network-" + a["artifact_id"]) for a in view["artifacts"]
                                             if a["role"].endswith("_response")]
                    result["passed"] = True
            except Exception:
                result["failures"].append(traceback.format_exc())
            finally:
                os.chdir(old_cwd)
                if peer:
                    peer.finish()
                    result["HTTP_requests"] = peer.requests
                    result["server_errors"] = peer.errors
                    if peer.errors:
                        result["passed"] = False
                        result["failures"].append(str(peer.errors))
        write(args.out / (name + ".json"), result)
        results.append({key: result[key] for key in ("case_id", "passed", "failures")})
        print(name, "PASS" if result["passed"] else "FAIL", flush=True)
    report = dict(passed=all(r["passed"] for r in results), cases=results, code_snapshot_digest=code_sha,
                  supplemental_cases=4, model_calls=0, tokenizer_calls=0,
                  scope="artificial full-size source controls, actual app/loopback/Popen; no real-model quality or tokenizer claim")
    write(args.out / "report.json", report)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
