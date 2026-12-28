"""Isolate the two 2024 Chroma construction paths on synthetic two-dimensional vectors.

Run in a disposable directory, new interpreter per case. No external embedding
model, server, persistence, PDF or credentials. Do not run with -O.
"""
from importlib.metadata import version, distributions
import json
import os
from pathlib import Path
import sqlite3
import sys

PIN = {"langchain": "0.1.11", "langchain-community": "0.0.29", "langchain-core": "0.1.36",
       "chromadb": "0.4.14", "chroma-hnswlib": "0.7.3"}


def main(case):
    if not __debug__ or case not in ("alone", "same", "named", "reverse", "rebind"):
        raise ValueError("one of alone, same, named, reverse, rebind, with assertions")
    if Path(".env").exists() or any(key in os.environ for key in ("IS_PERSISTENT", "CHROMA_API_IMPL")):
        raise ValueError("use a clean working directory and environment")
    for package, pin in PIN.items():
        if version(package) != pin:
            raise ValueError(package)
    os.environ.update(ANONYMIZED_TELEMETRY="False", HF_HUB_OFFLINE="1", TOKENIZERS_PARALLELISM="false",
                      OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", LANGCHAIN_TRACING_V2="false")

    def offline(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            raise RuntimeError("network disabled")

    sys.addaudithook(offline)
    from langchain.vectorstores import Chroma
    from langchain_core.documents import Document
    from langchain_core.embeddings import Embeddings

    # One target page per question. The nearest old piece says where to collect a camera.
    # No B piece is on page 8. Only the final repeat of A creates ties.
    data = {"A": [("相机到一楼领取", 8), ("押金另付", 7)],
            "B": [("请提交申请单", 3), ("领取时带证件", 6)]}
    locations = {"相机到一楼领取": 1, "押金另付": 4, "请提交申请单": 3, "领取时带证件": 2}

    class Fixed(Embeddings):
        def embed_documents(self, texts):
            return [[float(locations[text]), 0.] for text in texts]

        def embed_query(self, text):
            return [0., 0.]

    sequence = {"alone": "B", "same": "AB", "named": "AB", "reverse": "BA", "rebind": "ABA"}[case]
    report = []
    for label in sequence:
        kwargs = {"collection_name": "practice-" + label} if case == "named" else {}
        docs = [Document(page_content=text, metadata={"page": page, "run": label}) for text, page in data[label]]
        # Reassign one variable as in the notebook, without keeping previous clients in a list.
        db = Chroma.from_documents(documents=docs, embedding=Fixed(), **kwargs)
        assert db._client_settings.is_persistent is False and db._client_settings.anonymized_telemetry is False
        ids = db.get()["ids"]
        rows = db.similarity_search_with_score("借到的相机最晚几点归还？", k=min(3, len(ids)))
        top = [[doc.metadata["run"], doc.metadata["page"], float(distance)] for doc, distance in rows]
        sorted_pages = [doc.metadata["page"] for doc in db.similarity_search("借到的相机最晚几点归还？", k=1)]
        assert sorted_pages == [top[0][1]]
        report.append(dict(label=label, collection=db._collection.name, count=len(ids),
                           unique_ids=len(set(ids)), first_pages=sorted_pages, top=top, page_hit=8 in sorted_pages))
    return dict(case=case, steps=report, sqlite=sqlite3.sqlite_version, python=sys.version.split()[0],
                distribution_versions={d.metadata['Name']: d.version for d in distributions()})


def compare():
    import hashlib
    import subprocess
    from tempfile import TemporaryDirectory
    program = Path(__file__).resolve()
    keep = {"SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "NUMBER_OF_PROCESSORS",
            "PROCESSOR_ARCHITECTURE", "PATH", "LANG", "LC_ALL"}
    expected = {"alone": [2], "same": [2, 4], "named": [2, 2], "reverse": [2, 4], "rebind": [2, 4, 6]}
    results, versions = {}, None
    for case, counts in expected.items():
        for trial in range(2):
            with TemporaryDirectory() as work:
                env = {k: v for k, v in os.environ.items() if k.upper() in keep}
                env.update(TEMP=work, TMP=work, HOME=work, USERPROFILE=work, LOCALAPPDATA=work)
                proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(program), case],
                                      cwd=work, capture_output=True, env=env, timeout=60)
                if proc.returncode:
                    raise RuntimeError(proc.stderr.decode("utf8", "replace")[-1200:])
                data = json.loads(proc.stdout)
            steps = data.pop("steps")
            assert data.pop("case") == case
            if versions is None:
                versions = data
            assert data == versions
            assert [s["count"] for s in steps] == [s["unique_ids"] for s in steps] == counts
            assert trial == 0 or results[case] == steps
            results[case] = steps
    assert results["alone"][0]["top"] == results["named"][1]["top"] == [["B", 6, 4], ["B", 3, 9]]
    assert results["same"][1]["top"] == results["reverse"][1]["top"] == [
        ["A", 8, 1], ["B", 6, 4], ["B", 3, 9]]
    assert results["rebind"][-1]["top"][:2] == [["A", 8, 1], ["A", 8, 1]]
    return dict(versions=versions, cases=results, independent_runs_per_case=2,
                script_sha256=hashlib.sha256(program.read_bytes()).hexdigest())


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("enable assertions")
    print(json.dumps(compare() if sys.argv[1:] == ["--compare"] else main(sys.argv[1]),
                     ensure_ascii=True, sort_keys=True))
