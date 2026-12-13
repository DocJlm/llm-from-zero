"""Transfer the already staged release through an ephemeral loopback server. No GitHub writes."""
from argparse import ArgumentParser
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import urlopen

from prepare import ROOT, payload, tree
import site_release as consumer

HERE = Path(__file__).resolve().parent
WORKFLOW = ROOT/".github/workflows/pages.yml"
REVIEW = ROOT/"research/first-edition-review"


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


def inspect(stage, package, scratch, linter):
    proof = json.loads((package/"receipt.json").read_bytes())
    assert proof["rehearsal"] and proof["tag"] == "first-edition-rehearsal" and not proof["uploaded"]
    old = json.loads((REVIEW/"parallel-pairs-payload.json").read_bytes())
    assert proof["commit"] == old["commit"] and proof["trees"]["pages"] == old["stage_tree"]
    assert all(proof[k] == old[k] for k in ("tar_bytes","gzip_bytes","gzip_sha256"))
    assert consumer.digest(HERE/"prepare.py") == proof["driver"]
    assert consumer.digest(HERE/"site_release.py") == proof["consumer"]
    assert consumer.digest(Path(payload.__file__)) == proof["packer"]
    local = {key:stage/"release"/key for key in consumer.contract()["release"]}
    local[proof["package"]] = package/proof["package"]
    return transfer(proof, local, scratch, linter)


def transfer(proof, local, scratch, linter):
    """Exercise the consumer on loopback. Callers independently check their source inventories."""
    if not __debug__:
        raise RuntimeError("enable assertions")
    assert proof["rehearsal"] and proof["tag"] == "first-edition-rehearsal" and not proof["uploaded"]
    spec = consumer.contract()
    tag, name, commit = proof["tag"], proof["package"], proof["commit"]
    assert name == consumer.archive_name(commit) and local.keys() == spec["release"].keys() | {name}
    assert consumer.digest(HERE/"site_release.py") == proof["consumer"]
    assert consumer.digest(Path(payload.__file__)) == proof["packer"]
    assert local[name].stat().st_size == proof["gzip_bytes"] and consumer.digest(local[name]) == proof["gzip_sha256"]
    try:
        consumer.public_tag(proof["tag"])
    except ValueError:
        pass
    else:
        raise AssertionError("A rehearsal must never enter the public workflow")
    version = subprocess.check_output([str(linter),"-version"],text=True).splitlines()[0]
    subprocess.run([str(linter),"-no-color",str(WORKFLOW)],check=True)
    checks = subprocess.run([sys.executable,"-B","-X","utf8","-m","unittest","discover","-s","publishing"],
                            cwd=ROOT, capture_output=True, check=True, text=True)
    assert "Ran 11 tests" in checks.stderr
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
            endpoint = f"http://127.0.0.1:{server.server_port}/"+url[len(prefix):]
            with urlopen(endpoint,timeout=90) as response:
                assert response.status == 200 and int(response.headers["Content-Length"]) == size
                return consumer.checksum(response,size,out)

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
                  tests=11, local_http_responses=len(served), transferred=sum(r["size"] for r in records.values()),
                  read_back=tree(actual), sparse=paths, files={p.name:consumer.digest(p) for p in
                  [Path(__file__),HERE/"test_site_release.py",WORKFLOW]}, uploaded=False,
                  scope="HTTP loopback transport only. Actual Actions, GitHub API responses, public downloads and deployment untested.")
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage",type=Path)
    parser.add_argument("package",type=Path)
    parser.add_argument("actionlint",type=Path)
    args = parser.parse_args()
    result = inspect(args.stage.resolve(strict=True),args.package.resolve(strict=True),ROOT/"tmp",
                     args.actionlint.resolve(strict=True))
    (REVIEW/"pages-transport.json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result["local_http_responses"],result["transferred"],result["read_back"])
