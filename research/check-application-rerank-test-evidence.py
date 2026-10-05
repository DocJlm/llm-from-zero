"""Verify optional fresh evidence persistence and unchanged model assertions without rerunning models."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
current=ROOT/"labs/90-fusion-reranking/test_retrieval.py"
old=ROOT/"labs/90-fusion-reranking/results/reference-v1/inputs/lab90/test_retrieval.py"
old_tree=ast.parse(old.read_text(encoding="utf-8"))
new_tree=ast.parse(current.read_text(encoding="utf-8"))
old_class=next(n for n in old_tree.body if isinstance(n,ast.ClassDef))
new_class=next(n for n in new_tree.body if isinstance(n,ast.ClassDef))
assert len(old_class.body)==len(new_class.body)
for previous,new in zip(old_class.body,new_class.body,strict=True):
    if isinstance(previous,ast.FunctionDef) and previous.name=="test_04_actual_cpu_batch_repeat":
        assert ast.dump(ast.Module(body=previous.body[:-1],type_ignores=[]))==ast.dump(ast.Module(body=new.body[:-1],type_ignores=[]))
        assert ast.unparse(previous.body[-1]).startswith("lab.write(")
        assert ast.unparse(new.body[-1])=="save_optional_evidence(report)"
    else:
        assert ast.dump(previous)==ast.dump(new)
spec=importlib.util.spec_from_file_location("lab90_test_evidence",current)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
with patch.dict(os.environ,{},clear=True),patch.object(module.lab,"write",side_effect=AssertionError("Default must not write")):
    module.save_optional_evidence({"probe":"no actual model in this check"})
with tempfile.TemporaryDirectory(prefix="lab90-test-evidence-") as folder:
    path=Path(folder)/"evidence.json"
    value={"probe":"test persistence only, not model output"}
    with patch.dict(os.environ,{"LLM0_LAB90_TEST_EVIDENCE":str(path)},clear=True):
        module.save_optional_evidence(value)
        assert json.loads(path.read_text(encoding="utf-8"))==value
        original=path.read_bytes()
        try:
            module.save_optional_evidence({"changed":True})
        except FileExistsError:
            pass
        else:
            raise AssertionError("Existing evidence was overwritten")
        assert path.read_bytes()==original
result={"date":"2026-10-06","status":"optional_evidence_persistence_passed","model_assertions_AST_unchanged":True,
        "current_test_sha256":hashlib.sha256(current.read_bytes()).hexdigest(),
        "original_test_sha256":hashlib.sha256(old.read_bytes()).hexdigest(),
        "default_no_write":True,"explicit_new_path_written":True,"existing_path_preserved":True,
        "model_loading_or_forward":False}
with (ROOT/"research/application-rerank-test-evidence-check.json").open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(result,stream,ensure_ascii=False,indent=2);stream.write("\n")
print(json.dumps(result,ensure_ascii=False))
