"""Compare the instructor's five Git versions. Execute only pinned, reviewed examples."""
from difflib import SequenceMatcher
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / ".references/p2s-writer-20261213"
OUT = ROOT / "research/manifests/p2s-talk2-20261213.json"
FILENAME = "_posts/2023-06-24-聊聊如何为python程序debug.md"
HISTORY = [
    {
        "ref": "8295ecb65240cdb06407ff076760e8d33f2298ce",
        "date": "2023-10-30T03:50:08Z",
        "sha": "a4756ffe8389e8d133ac059bfe644e69b9d5ed0c"
    },
    {
        "ref": "91df1ac58b16ca19820e05927973da8bdb516a43",
        "date": "2023-09-21T11:58:58Z",
        "sha": "3f22aa38f534ac62dc229a866f8fc30f9db66fc7"
    },
    {
        "ref": "6fd7c13f881d80c042c3a0d98eb6c34d8989be04",
        "date": "2023-09-21T11:44:41Z",
        "sha": "19cc88a11faecf6d281b23c457f05d8b3808e6fe"
    },
    {
        "ref": "dbe289bd37d7629f1fbd333c50c58003db4c8955",
        "date": "2023-09-21T11:41:01Z",
        "sha": "3685e64d6bb4d592f0a50358f9ade01c18b0b4ad"
    },
    {
        "ref": "2c71d017cea2f96f74624c30c5dca59a3a2bcb0d",
        "date": "2023-06-24T15:48:50Z",
        "sha": "bb787d4ced0598a9e60325adde1dd8421915ebc5"
    }
]
VERSION = "c7417e0d1bfd2686c007155575f965379679edbd"
SHA = "9082a5d4ff691ba5217549b90abbdace0cba51cc66c018124ec25f23f37a8b4b"


def inputs():
    versions, images = [], []
    tree = json.loads((BASE / "Azula_blogs.github.io.json").read_bytes())
    assert not tree["truncated"] and tree["sha"] == VERSION
    ent, = [e for e in tree["tree"] if e["path"] == FILENAME]
    assert ent["sha"] == HISTORY[0]["sha"]
    for i, check in enumerate(HISTORY):
        data = (BASE / ("talk2.md" if not i else check["sha"] + ".md")).read_bytes()
        assert sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == check["sha"]
        lines = data.decode().splitlines()
        info = dict(**check, bytes=len(data), lines=len(lines), sha256=sha256(data).hexdigest())
        if not i:
            assert info["sha256"] == SHA
            final = data
            content = lines
        else:
            if i == 1:
                assert final.split(b"\n", 4)[4] == data
            changes = SequenceMatcher(None, previous, lines, autojunk=False)
            info["from_newer_zero_based_half_open"] = [op for op in changes.get_opcodes() if op[0] != "equal"]
        previous = lines
        versions.append(info)
    for n, line in enumerate(content, 1):
        match = re.search(r'!\[[^]]+\]\((https://[^)]+\.png)\)', line)
        if not match:
            continue
        data = (BASE / f"figure-{n:03d}.png").read_bytes()
        assert data.startswith(b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", data[16:24])
        images.append(dict(line=n, url=match[1], sha256=sha256(data).hexdigest(),
                           bytes=len(data), width=width, height=height))
    assert len(images) == 16
    return content, dict(repo="limafang/Azula_blogs.github.io", revision=VERSION, path=FILENAME,
                         versions=versions, linked_png=images, september_body_equals_october_without_header=True)


def probe(exe, source, work):
    dest = work / "demo.py"
    version = subprocess.check_output([exe, "-V"]).decode().strip()
    runs = []

    def run(a, b, *, opt=(), args=(), commands="", status=0, change=None, inline=False, again=None):
        code = "\n".join(source[a-1:b]) + "\n"
        if inline:
            code = code.strip().strip("`") + "\n"
        if again:
            code += "\n".join(source[again[0]-1:again[1]]) + "\n"
        if change:
            assert code.count(change[0]) == 1
            code = code.replace(*change)
        dest.write_bytes(code.encode())
        cmd = [exe, "-I", "-S", "-B", "-X", "utf8", *opt, "demo.py", *args]
        p = subprocess.run(cmd, input=commands.encode(), capture_output=True, cwd=work, timeout=25)
        stdout, stderr = (s.decode("utf8").replace("\r", "") for s in (p.stdout, p.stderr))
        if p.returncode != status:
            raise RuntimeError((version, a, b, p.returncode, stdout[-220:], stderr[-280:]))
        runs.append(dict(first=a, last=b, inline=inline, substitution=change, appended=again,
                         code_sha256=sha256(code.encode()).hexdigest(), flags=opt, args=args,
                         commands=commands.splitlines(), status=status))
        return stdout, stderr

    for line, token in [(64, "printf"), (76, "print")]:
        out, err = run(line, line, inline=True, status=int(line == 64))
        if token == "printf":
            assert "NameError" in err and "printf" in err
        else:
            assert out.strip() == "hello"
    out, err = run(37, 43, change=("range(10,20)", "rang(10,20)"), status=1)
    assert "NameError" in err and "rang" in err and "SyntaxError" not in err
    left = run(37, 43)[0]
    right = run(47, 53)[0]
    assert left == right == run(84, 90)[0]
    results = [int(s.split()[0]) for s in left.splitlines()]
    assert results == [11, 13, 17, 19]
    witness = [run(37, 43, change=("10,20", f"10,{n}"))[0].splitlines()[-1].split()[0] for n in [19, 20]]
    assert witness == ["17", "19"]
    trace = [int(v) for v in run(96, 103)[0].splitlines() if v.isdigit()]
    assert trace == list(range(10, 21))
    out, err = run(153, 160, status=1)
    assert "AssertionError" in err and out == left and run(153, 160, opt=["-O"])[0] == left
    out, err = run(335, 344)
    assert out == left and err.splitlines() == [f"INFO:root:{n}" for n in trace]
    out, err = run(367, 378)
    log = work / "log.txt"
    saved = [int(re.search(r"INFO - (\d+)-<module>", s)[1]) for s in log.read_text().splitlines()]
    assert saved == trace and not err and out == left
    levels = []
    for a, b, again in [(577, 585, None), (591, 599, None), (577, 585, (591, 599))]:
        _, err = run(a, b, again=again)
        levels.append([line.split(":")[0] for line in err.splitlines()])
    assert levels[0] == ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    assert levels[1] == levels[0][2:] and levels[2] == levels[0] * 2
    assert "integers" in run(504, 509, status=2)[1]
    assert "integers='6'" in run(504, 509, args=["6"])[0]

    out, err = run(47, 53, opt=["-m", "pdb"], commands="b 4, num >= 18\nc\np (num,i,j)\nn\np (num,i,j)\nc\np (num,i,j)\nn\np (num,i,j)\nq\n")
    values = re.findall(r"\((\d+), (\d+), ([\d.]+)\)", out)
    assert len(values) == 4 and values[1:] == [("18", "2", "9.0"), ("20", "2", "9.0"), ("20", "2", "10.0")], out
    stops = []
    for a, b, commands in [(459, 467, "c\n"), (480, 489, "c\n" + "p num\nc\n" * 11)]:
        out, err = run(a, b, commands=commands)
        lines = list(map(int, re.findall(r"demo\.py\((\d+)\)<module>", out)))
        stops.append(lines)
        if a == 480:
            assert list(map(int, re.findall(r"\(Pdb\) (\d+)\n", out))) == trace
    first = 2 if version.startswith("Python 3.13.") else 3
    assert stops == [[first], [first] + [first+2]*11], stops
    return dict(python=version, isolated_flags=["-I", "-S", "-B", "-X", "utf8"], runs=runs,
                endpoints=trace, primes=results, last_prime_stop_19_then_20=list(map(int,witness)),
                log_values=saved, levels=levels, argparse_type="str", pdb_values=values, trace_stops=stops)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    text, result = inputs()
    result["checker"] = sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    result["checks"] = []
    for exe in [ROOT / ".venv/Scripts/python.exe",
                ROOT / ".references/lab-source-replay-20261211/runtime/stdlib/Scripts/python.exe"]:
        with TemporaryDirectory(dir=ROOT / "tmp") as work:
            row = probe(exe, text, Path(work))
            print(row["python"], len(row["runs"]), row["pdb_values"], row["trace_stops"])
            result["checks"].append(row)
    raw = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode()
    if sys.argv[1:] == ["--write"]:
        OUT.write_bytes(raw)
    elif sys.argv[1:] or OUT.read_bytes().replace(b"\r\n", b"\n") != raw:
        raise SystemExit("evidence changed")
