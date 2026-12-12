"""Check the distributed exercise against both frozen sources and the live lesson."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

STEM = "parallel-pairs"
SCRIPT = HERE / "parallel-pairs-reader.js"
LAB = Path("labs/34-data-pipeline/parallel")
ZIP = Path("labs/parallel-pairs/parallel-pairs.zip")
PAGES = ["course/08-data-pretraining/data-provenance", "course/08-data-pretraining/data-cleaning-dedup",
         "course/14-evaluation-reliability/test-contamination"]


def receipt(tag):
    return HERE / f"{STEM}-{tag}.json"


def check_copy(saved, work, mode):
    assert digest(saved) == digest(ROOT / "docs/public" / ZIP)
    targets = [(LAB / p).as_posix() for p in ["README.md", "pairs.py", "test_pairs.py", "cards.json", "results.json"]]
    with TemporaryDirectory(dir=work) as tmp:
        dest = Path(tmp)
        with ZipFile(saved) as z:
            assert sorted(z.namelist()) == sorted(targets) and z.testzip() is None
            for name in targets:
                raw = z.read(name)
                assert raw == (ROOT / name).read_bytes()
                (dest / name).parent.mkdir(exist_ok=True, parents=True)
                (dest / name).write_bytes(raw)

        def run(*args, reject=None):
            proc = subprocess.run([sys.executable, "-B", "-S", "-X", "utf8", *args],
                                  cwd=dest, capture_output=True, timeout=120)
            if reject:
                assert proc.returncode and reject in proc.stderr, proc
                return proc.returncode
            assert not proc.returncode, proc.stderr
            return proc.stdout, proc.stderr

        program = LAB / "pairs.py"
        path = dest / LAB / "results.json"
        reference = read(path)
        demo = json.loads(run(program)[0])
        assert reference["cards"] == demo
        assert b"OK: six cards" in run(program, "--check")[0]
        assert b"Ran 6 tests" in run("-m", "unittest", "discover", "-s", LAB)[1]
        source = ROOT / ".references/leedl-translation-20261213"
        a, b = [source / f"{name}-test.tgz" for name in ["Vento1997", "brantjao"]]
        archive = source / (("Vento1997" if mode == "normal" else "brantjao") + "-ted2020.tgz")
        tests = json.loads(run(program, "--tests", a, b)[0])
        assert tests == reference["tests"] == dict(rows=4000, distinct=3985, by_position=0,
            unambiguous=3982, duplicate_counts=[2, 4, 12], placeholder_only=True)
        swap = run(program, "--tests", b, a, reject=b"test_a SHA-256 mismatch")
        corpus = json.loads(run(program, "--corpus", archive)[0])
        independent = read(ROOT / "research/manifests/leedl-hw5-split-20261213.json")["audit"]
        assert corpus == reference["corpus"] and corpus["membership_sha256"] == independent["split_sha256"]
        for name in ("source", "target", "pair"):
            row = independent["overlap"][name]
            assert corpus[name] == dict(rows=row["seen_valid_rows"], keys=row["common_keys"])
        for k in ("train", "valid"):
            assert corpus[k] == independent["split"][k]
        for k in ("raw", "retained"):
            assert corpus[k] == independent["filtered"][k]
        reference["cards"]["same_words"][2]["id"] = 6
        path.write_text(json.dumps(reference), encoding="utf8")
        altered = run(program, "--check", reject=b"Mismatch: cards")
        info = dict(sha256=digest(saved), members=targets, python=sys.version.split()[0], tests=6,
                    inputs={p.name: digest(p) for p in (a, b, archive)}, replay=corpus, alignment=tests,
                    swapped_exit=swap, altered_exit=altered)
        return info, demo, read(dest / LAB / "cards.json")


def verify(data, demo, cards):
    assert not data["errors"], data["errors"]
    assert [v["width"] for v in data["visits"]] == [320, 390, 1280, 360]
    left = cards["checks"]
    right = [left[i-1] for i in cards["export"]]
    orders = [demo["position"], *demo["same_words"], demo["by_id"]]
    assert len(orders) == 8
    for visit in data["visits"]:
        assert visit["mobile"] == (visit["width"] == 360)
        if not visit["mobile"]:
            assert len(visit["arrivals"]) == 4
            for step in visit["arrivals"]:
                assert step["focused"] and step["visible"] and not step["width"], step
        assert visit["table"] == [["只看英文", "69", "37"], ["只看中文", "55", "31"],
                                  ["英文和对应中文都相同", "42", "21"]], visit["table"]
        for i, (case, order) in enumerate(zip(visit["cases"], orders, strict=True)):
            assert not case["crops"] and not case["width"], case
            if visit["mobile"]:
                assert case["dark"] and case["touch"]
            assert case["counts"] == [str(order[k]) + "/6" for k in ("word", "label", "id")], case
            assert case["pressed"] == [("按行号" if i == 0 else "按编号" if i == 7 else "按英文")]
            assert case["option"] == (i-1 if 1 <= i <= 6 else -1)
            note = ["移到了末尾", "浅色", "浅色", "R1 和 R5", "浅色", "恰好找回", "浅色", "编号只出现一次"][i]
            assert note in case["note"], case["note"]
            for j, (row, k) in enumerate(zip(case["rows"], order["rows"], strict=True)):
                x, y = left[j], right[k-1]
                assert row["left"] == [f"甲 {j+1}", x["word"], x["label"], x["id"]], row
                assert row["right"] == [f"乙 {k}", y["word"], y["label"], y["id"]], row
                assert row["same"] == (x["id"] == y["id"])
                assert row["verdict"] == ("同一张" if row["same"] else "已错位")


def visit(mode, cli, work, folder, port):
    assert mode in ["normal", "pages"]
    stamp = read(receipt("build"))
    site = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/"
    page_hashes = {}
    for slug in PAGES:
        path = folder / "zh-cn" / (slug + ".html")
        with urlopen(site + slug, timeout=30) as r:
            assert r.read() == path.read_bytes()
        page_hashes[slug] = digest(path)
    cfg = dict(root=site, work=work.as_posix(), mode=mode)
    def ui(script, config):
        fn = work / f"{script.stem}-{mode}.js"
        fn.write_text(script.read_text("utf8").replace("__CONFIG__", json.dumps(config)), encoding="utf8")
        return import_module("kimi-sparse").exercise(cli, fn)
    data = ui(SCRIPT, cfg)
    write(work / f"trace-{mode}.json", data)
    package, demo, cards = check_copy(work / (mode + ".zip"), work, mode)
    verify(data, demo, cards)
    plan = read(receipt("search-cases"))["targets"][-4:]
    searches = [[r["query"], r["target"].removeprefix("/llm-from-zero/zh-cn/")] for r in plan]
    target = work / ("dialog-" + mode)
    target.mkdir(exist_ok=True)
    script = HERE / "han-titles.js"
    result = ui(script, dict(root=site, work=target.as_posix(), checks=searches))
    assert not result["errors"] and len(result["cases"]) == 12
    assert all(r["page"] == r["width"] and r["focused"] and r["visible"] for r in result["cases"])
    screens = [work / name for v in data["visits"] for name in v["shots"]]
    assert len(screens) == 5
    screens += sorted(target.glob("*.png"))
    data.update(commit=stamp["commit"], port=port, pages=page_hashes, package=package, checker=digest(SCRIPT),
                search=result, search_script=digest(script), driver=digest(Path(__file__)),
                screens={p.relative_to(work).as_posix(): digest(p) for p in screens})
    write(receipt("reader-" + mode), data)
    print(mode, len(data["visits"]), package, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    visit(sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]), int(sys.argv[5]))
