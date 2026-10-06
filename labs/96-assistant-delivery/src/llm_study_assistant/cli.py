"""Local command entry point. JSON files are explicitly chosen by the operator."""

import argparse
import json
import sys
import threading
from pathlib import Path

from .jsonio import AppError, loads, new_id, obj, require
from .resources import data, release_manifest, runtime_extensions, source_manifest, validate
from .runtime import Runtime


def input_file(path, cap=262144):
    with Path(path).open("rb") as stream:
        return loads(stream.read(cap + 1), cap=cap)


def parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--workspace", default=argparse.SUPPRESS)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    root = argparse.ArgumentParser(prog="llm-study", parents=[common])
    sub = root.add_subparsers(dest="command", required=True)

    def command(name, *, group=None, writable=False):
        target = sub if group is None else group
        p = target.add_parser(name, parents=[common])
        p.set_defaults(writable=writable, action=name)
        return p

    def group(name):
        return sub.add_parser(name, parents=[common]).add_subparsers(required=True)

    command("init", writable=True)
    command("doctor")
    task = command("create", group=group("task"), writable=True)
    task.set_defaults(action="task_create")
    task.add_argument("--title", required=True)
    task.add_argument("--task-id")
    task.add_argument("--operation-id")
    ask = command("ask", writable=True)
    ask.add_argument("--task", required=True)
    ask.add_argument("--query", required=True)
    ask.add_argument("--top-k", type=int)
    ask.add_argument("--request-id")
    ask.add_argument("--generate", action="store_true")
    replay = command("replay", writable=True)
    replay.add_argument("--task", required=True)
    replay.add_argument("--fixture", required=True)
    replay.add_argument("--request-id")
    show = command("show")
    show.add_argument("--attempt", required=True)
    show.add_argument("--artifact")
    show.add_argument("--after-seq", type=int, default=0)
    for name in ("history", "tasks", "notes"):
        p = command(name)
        p.add_argument("--limit", type=int, default=20)
        p.add_argument("--cursor")
        if name == "history":
            p.add_argument("--task", required=True)
    note_group = group("note")
    p = command("show", group=note_group)
    p.set_defaults(action="note_show")
    p.add_argument("--note", required=True)
    p = command("save", group=note_group, writable=True)
    p.set_defaults(action="note_save")
    p.add_argument("--input", required=True)
    p = command("review", writable=True)
    p.add_argument("--input", required=True)
    p = command("operation")
    p.add_argument("--id", required=True)
    p = command("recompute", writable=True)
    p.add_argument("--attempt", required=True)
    p.add_argument("--request-id")
    for group_name, name, action in (("corpus", "import", "corpus_import"), ("policy", "update", "policy_update")):
        p = command(name, group=group(group_name), writable=True)
        p.set_defaults(action=action)
        p.add_argument("--input", required=True)
    p = command("model", group=group("config"), writable=True)
    p.set_defaults(action="model_configure")
    selection = p.add_mutually_exclusive_group(required=True)
    selection.add_argument("--input")
    selection.add_argument("--profile")
    selection.add_argument("--disable", action="store_true")
    p = command("serve", writable=True)
    p.add_argument("--port", type=int)
    return root


def doctor(workspace):
    checks = []
    config_sha = manifest_sha = None
    present = (Path(workspace) / 'app.sqlite3').is_file()
    try:
        _, manifest_sha = release_manifest(required=True)
        checks.append(dict(name="release_package", status="passed", code=None))
        runtime_extensions()
        from .server import load_web_assets
        load_web_assets()
        checks.append(dict(name="web_assets", status="passed", code=None))
        for name, type_name in (("course-pack", "CorpusPack"), ("default-policy", "Policy"),
                                ("default-config", "RuntimeConfig"), ("retrieval-config", "RetrievalConfig"),
                                ("limits", "Limits"), ("prompt-template", "PromptTemplate"),
                                ("replay-fixtures", "ReplayLibrary"), ("vllm-profile.example", "GenerationProfile")):
            data(name, type_name)
        checks.append(dict(name="packaged_data_shapes", status="passed", code=None))
        if present:
            with Runtime(workspace) as app:
                config_sha = app.status()["config_sha256"]
            checks.append(dict(name="workspace", status="passed", code=None))
        else:
            checks.append(dict(name="workspace", status="not_run", code="workspace_not_initialized"))
    except (AppError, OSError) as exc:
        checks.append(dict(name="integrity_or_workspace", status="failed", code=exc.code if isinstance(exc, AppError) else "file_error"))
    # A missing app schema must still produce a diagnostic without reading a
    # repository fallback or recursively loading the missing file again.
    return obj("doctor_report", status="failed" if any(c['status'] == 'failed' for c in checks) else "ready",
               package_manifest_sha256=manifest_sha, config_sha256=config_sha,
               workspace_present=present, checks=checks, model_contacted=False)


def execute(args):
    workspace = getattr(args, "workspace", None)
    require(workspace is not None, "workspace_required", "请通过 --workspace 指定工作目录。")
    if args.action == "doctor":
        return doctor(workspace)
    if args.action == "serve":
        return serve_workspace(args, workspace)
    with Runtime(workspace, writable=args.writable, initialize=args.action == "init") as app:
        action = args.action
        if action == "init":
            return app.status()
        if action == "task_create":
            return app.create_task(obj("task_create", operation_id=args.operation_id or new_id("create"),
                                       task_id=args.task_id or new_id("task"), title=args.title))
        if action in ("ask", "replay"):
            with app.store.snapshot() as con:
                config, _, _ = app._context(con)
            request = obj("ask", request_id=args.request_id or new_id("request"), task_id=args.task,
                          query="", collections=config["default_collections"], top_k=config["default_top_k"], mode="extract")
            if action == "ask":
                request.update(query=args.query, top_k=args.top_k if args.top_k is not None else config["default_top_k"],
                               mode="generate" if args.generate else "extract")
            else:
                fixture = next((f for f in data("replay-fixtures", "ReplayLibrary")["fixtures"] if f["fixture_id"] == args.fixture), None)
                require(fixture is not None, "fixture_missing")
                request.update({key: fixture[key] for key in ("query", "collections", "top_k")})
                request.update(mode="replay_fixture", fixture_id=args.fixture)
            return app.ask_wait(request)
        if action == "show":
            return app.read_attempt(args.attempt, args.artifact, args.after_seq)
        if action == "tasks":
            return app.tasks(args.limit, args.cursor)
        if action == "notes":
            return app.notes(args.limit, args.cursor)
        if action == "history":
            return app.history(args.task, args.limit, args.cursor)
        if action == "note_show":
            return app.read_note(args.note)
        if action == "note_save":
            return app.save_note(input_file(args.input))
        if action == "review":
            return app.review(input_file(args.input))
        if action == "operation":
            return app.operation(args.id)
        if action == "recompute":
            return app.recompute_wait(obj("recompute", request_id=args.request_id or new_id("request"),
                                           source_attempt_id=args.attempt, mode="extract"))
        if action == "corpus_import":
            return app.import_documents(input_file(args.input, 2097152))
        if action == "policy_update":
            return app.update_policy(input_file(args.input))
        if action == "model_configure":
            request = input_file(args.input) if args.input else obj(
                "model_configure", operation_id=new_id("configure"),
                expected_config_sha256=app.status()["config_sha256"],
                generation_profile=None if args.disable else input_file(args.profile))
            return app.configure_model(request)
    raise AppError("command_unknown")


def serve_workspace(args, workspace):
    from .server import HTTPService

    require(args.port is None or 1 <= args.port <= 65535, "invalid_port")
    with Runtime(workspace, writable=True) as app:
        service = HTTPService(app, port=args.port)
        try:
            service.start()
            # This dedicated startup message is the only capability display.
            # No connection file, URL parameter, database entry, or regular log.
            if getattr(args, "json", False):
                print(json.dumps(dict(schema_version="lab96.connection.v1", kind="connection_info",
                                      url=service.origin + "/", capability=service.capability,
                                      instruction="仅在当前页面粘贴令牌；Ctrl+C 结束服务。"), ensure_ascii=False), flush=True)
            else:
                print(f"本地学习区：{service.origin}/\n本次连接令牌：{service.capability}\n"
                      "仅在当前页面粘贴令牌；Ctrl+C 结束服务。", flush=True)
            while True:
                threading.Event().wait(1)
        except KeyboardInterrupt:
            pass
        finally:
            service.close()


def display(value, as_json):
    if as_json or value["kind"] not in ("attempt_view", "receipt"):
        print(json.dumps(value, ensure_ascii=False, indent=2))
        return
    if value["kind"] == "receipt":
        print(f"操作 {value['operation_id']}：{value['outcome']}；目标 {value['target_id']}；修订 {value['result_revision']}")
        return
    attempt = value["attempt"]
    label = {"extract": "原文摘录", "generate": "模型候选", "replay_fixture": "固定响应重放（作者构造）"}[attempt["request"]["mode"]]
    print(f"{label} | {attempt['status']} | {attempt['attempt_id']}")
    print(f"资料状态：{value['visibility']}；停止原因：{attempt['stop_reason']}")
    if value["draft"]:
        draft = value["draft"]
        current_review = value["review"]["overall"] if value.get("review") else draft["initial_review_state"]
        print(f"草稿：{draft['draft_id']}；审核：{current_review}")
        for claim in draft["answer"]["claims"]:
            print("\n" + claim["text"])
            print("来源：" + "、".join(c["evidence_id"] for c in claim["citations"]))
        if draft["answer"]["follow_up"]:
            print(draft["answer"]["follow_up"])
        print("\n保存是单独操作；是否已提交，请查询对应操作回执或笔记。")


def main(argv=None):
    # A Windows redirected console can otherwise emit the local code page,
    # including under Python -I (which ignores PYTHONUTF8). JSON and Chinese
    # source excerpts must retain the same UTF-8 bytes across CLI consumers.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='strict')
    args = parser().parse_args(argv)
    try:
        result = execute(args)
        if result is None:  # serve has its own dedicated startup description.
            return 0
        display(result, getattr(args, "json", False))
        if result["kind"] == "attempt_view":
            return 0 if result["attempt"]["status"] == "completed" else 1
        if result["kind"] == "doctor_report":
            return 0 if result["status"] == "ready" else 1
        return 0
    except (AppError, OSError) as exc:
        error = obj("api_error", error_code=exc.code if isinstance(exc, AppError) else "file_error",
                    message=(exc.message if isinstance(exc, AppError) else str(exc))[:512],
                    correlation_id=new_id("error"), retryable=False)
        print(json.dumps(error, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
