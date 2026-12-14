"""Transfer the already staged release through an ephemeral loopback server. No GitHub writes."""
from argparse import ArgumentParser
from collections import Counter
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

from prepare import ROOT, inspect_stage, payload, tree
import site_release as consumer

HERE = Path(__file__).resolve().parent
WORKFLOW = ROOT/".github/workflows/pages.yml"


def check_sparse(sparse, site):
    paths = [ln.strip()[1:] for ln in WORKFLOW.read_text("utf8").splitlines() if ln.strip().startswith("/")]
    # The source includes .vitepress. These exact paths are independent of public tar membership.
    assert sorted(paths) == sorted(["publishing/site_release.py", "scripts/pages-downloads.json",
                                    "docs/.vitepress/theme/data/catalog.json", "docs/public/labs/archive-checksums.txt"])
    for key in paths:
        path = sparse/key
        path.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/key,path)
    run = subprocess.check_output([sys.executable,"-B","-X","utf8","-c",
        "import site_release as s; a=s.contract(); print(len(a['catalog']),len(a['labs']),len(a['release']))"],
        cwd=sparse/"publishing",text=True)
    assert run.strip() == f"{site['pages']} {site['local']+site['remote']} {site['remote']}"
    return paths


def local_tag(proof):
    consumer.need(proof["uploaded"] is False, "Local checks require an unpublished package")
    if proof["tag"] == "first-edition-rehearsal":
        consumer.need(proof["rehearsal"] is True, "Rehearsal flag mismatch")
    else:
        consumer.public_tag(proof["tag"])
        consumer.need(proof["rehearsal"] is False, "Final tag marked as a rehearsal")


def inspect(stage, package, scratch, linter, reference=None):
    if not __debug__:
        raise RuntimeError("enable assertions")
    payload.plain(package)
    payload.plain(package/"receipt.json")
    proof = json.loads((package/"receipt.json").read_bytes())
    local_tag(proof)
    current, files = inspect_stage(stage, proof["commit"])
    for field, expected in current.items():
        consumer.need(proof[field] == expected, "Stage changed after packaging: "+field)
    if reference:
        old = json.loads(reference.read_bytes())
        pages = old["stage_tree"] if "stage_tree" in old else old["trees"]["pages"]
        consumer.need(proof["trees"]["pages"] == pages and
                      all(proof[k] == old[k] for k in ("commit","tar_bytes","gzip_bytes","gzip_sha256")),
                      "Package differs from the selected reference")
    archive = package/current["package"]
    payload.plain(archive)
    consumer.need(archive.stat().st_size == proof["gzip_bytes"] and
                  consumer.digest(archive) == proof["gzip_sha256"], "Local archive changed")
    payload.replay(archive, files, proof["tar_bytes"])
    local = {key:stage/"release"/key for key in consumer.contract()["release"]}
    local[current["package"]] = archive
    return transfer(proof, local, scratch, linter)


def transfer(proof, local, scratch, linter):
    """Exercise the consumer on loopback. Callers independently check their source inventories."""
    if not __debug__:
        raise RuntimeError("enable assertions")
    local_tag(proof)
    spec = consumer.contract()
    tag, name, commit = proof["tag"], proof["package"], proof["commit"]
    assert name == consumer.archive_name(commit) and local.keys() == spec["release"].keys() | {name}
    assert consumer.digest(HERE/"site_release.py") == proof["consumer"]
    assert consumer.digest(Path(payload.__file__)) == proof["packer"]
    assert local[name].stat().st_size == proof["gzip_bytes"] and consumer.digest(local[name]) == proof["gzip_sha256"]
    if proof["rehearsal"]:
        try:
            consumer.public_tag(tag)
        except ValueError:
            pass
        else:
            raise AssertionError("A rehearsal must never enter the public workflow")
    version = subprocess.check_output([str(linter),"-version"],text=True).splitlines()[0]
    subprocess.run([str(linter),"-no-color",str(WORKFLOW)],check=True)
    checks = subprocess.run([sys.executable,"-B","-X","utf8","-m","unittest","discover","-s","publishing"],
                            cwd=ROOT, capture_output=True, check=True, text=True)
    summary = re.search(r"^Ran (\d+) tests? in ", checks.stderr, re.MULTILINE)
    assert summary and int(summary[1]) > 0 and checks.stderr.strip().endswith("OK"), checks.stderr
    records = {k:dict(browser_download_url=consumer.ASSETS+tag+"/"+k, size=f.stat().st_size)
               for k,f in local.items()}
    served = Counter()

    class Local(BaseHTTPRequestHandler):
        def log_message(self,*_):
            pass

        def do_GET(self):
            key = self.path[1:]
            if key not in local:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type","application/octet-stream")
            self.send_header("Content-Length",str(local[key].stat().st_size))
            self.end_headers()
            with local[key].open("rb") as source:
                shutil.copyfileobj(source,self.wfile,length=consumer.BLOCK)
            served[key] += 1

    with TemporaryDirectory(dir=scratch) as folder, ThreadingHTTPServer(("127.0.0.1",0),Local) as server:
        work = Path(folder)
        paths = check_sparse(work/"sparse", proof["site"])
        directory = work / "site"
        def fetch(url,size,out=None):
            prefix = consumer.ASSETS+tag+"/"
            assert url.startswith(prefix) and url[len(prefix):] in local
            conn = HTTPConnection("127.0.0.1",server.server_port,timeout=90)
            try:
                conn.request("GET","/"+url[len(prefix):])
                with conn.getresponse() as response:
                    assert response.status == 200 and int(response.headers["Content-Length"]) == size
                    return consumer.checksum(response,size,out)
            finally:
                conn.close()

        worker = Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            site, members = consumer.materialize(records,tag,commit,proof["gzip_sha256"],directory,spec,fetch)
        finally:
            server.shutdown()
            worker.join()
        assert served == Counter(local.keys())
        assert site == proof["site"] and tree(members) == proof["tree_deployed"]
        # Re-open each restored file instead of trusting only the stream passed to the writer.
        actual = {f.relative_to(directory).as_posix():(f.stat().st_size,consumer.digest(f))
                  for f in payload.enumerate_files(directory)}
        assert actual == members
    result = dict(prepared=proof, python=platform.python_version(), lint=dict(version=version,sha256=consumer.digest(linter)),
                  tests=int(summary[1]), local_http_responses=len(served), transferred=sum(r["size"] for r in records.values()),
                  read_back=tree(actual), sparse=paths, files={p.name:consumer.digest(p) for p in
                  [Path(__file__),*sorted(HERE.glob("test*.py")),WORKFLOW]}, uploaded=False,
                  scope="HTTP loopback transport only. Actual Actions, GitHub API responses, public downloads and deployment untested.")
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage",type=Path)
    parser.add_argument("package",type=Path)
    parser.add_argument("actionlint",type=Path)
    parser.add_argument("--scratch",type=Path,help="Existing directory for temporary files, defaults to package directory")
    parser.add_argument("--report",type=Path,help="New output file, defaults to transport.json in the package directory")
    parser.add_argument("--reference-payload",type=Path,help="Also compare to a previously reviewed payload")
    args = parser.parse_args()
    package = args.package.resolve(strict=True)
    report = args.report or package/"transport.json"
    consumer.need(not report.exists(), "Choose a new transport report path")
    result = inspect(args.stage.resolve(strict=True),package,(args.scratch or package).resolve(strict=True),
                     args.actionlint.resolve(strict=True),args.reference_payload)
    with report.open("xb") as output:
        output.write((json.dumps(result,indent=2)+"\n").encode())
    print(result["local_http_responses"],result["transferred"],result["read_back"])
