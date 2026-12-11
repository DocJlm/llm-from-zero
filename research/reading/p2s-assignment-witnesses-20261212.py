"""Read only the pre-reviewed, fixed Git blobs. Offline. Never fetch or submit."""
import ast
import calendar
import collections
import contextlib
import hashlib
import io
import itertools
import json
import math
import platform
import re
import string
import subprocess
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
MANIFESTS = ROOT / "research/manifests"
NOTES = MANIFESTS / (HERE.stem + ".json")
COURSE = MANIFESTS / "datawhalechina--learn-python-the-smart-way-v2.json"
ANNOUNCEMENT = MANIFESTS / "p2s-announcement-20261211.json"

# First line of each reviewed solution, by local file, then question, then method.
SOLUTIONS = {
    2: [[32], [74], [136], [192], [255]],
    3: [[78], [161], [210], [271], [323]],
    4: [[57, 89], [165, 173], [231, 241], [305, 312], [363, 376]],
    5: [[72, 98], [161, 177], [232, 244], [316, 326], [393, 413, 437]],
    6: [[56, 75], [136, 159, 180], [253, 285], [351, 393], [498, 534]],
    7: [[63, 75], [147, 158], [240, 247], [298, 319], [382]],
    8: [[79, 97], [139], [188, 233], [311, 361], [434, 469]],
}
FENCE = re.compile(r"^([ \t]*)\x60{3}(\w*)[ \t]*\n(.*?)^\1\x60{3}[ \t]*$", re.M | re.S)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked(path, meta):
    raw = path.read_bytes()
    require(len(raw) == meta["bytes"] and sha(raw) == meta["sha256"], path)
    blob = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
    require(blob == meta["blob_sha"], path)
    return raw


def inputs():
    raw = NOTES.read_bytes().replace(b"\r\n", b"\n")
    require(sha(raw) == "1a40feee1b28ee09157c787a3387c606b93acc39a5cd3acee4d29f452bc414ba",
            "Unexpected input list. Review all sources before changing the pin.")
    meta = json.loads(raw)
    files = {}
    for repo in meta["github"].values():
        for item in repo["files"]:
            name = item["local"]
            data = checked(ROOT / meta["snapshot_root"] / name, item)
            if name.startswith("Task") or name == "TYUT.md":
                key = int(name[4:6]) if name.startswith("Task") else 0
                files[key] = data.decode().replace("\r\n", "\n")
    course = json.loads(COURSE.read_bytes())
    catalog = {e["path"]: e for e in course["files"]}
    require(course["commit"] == "9c683d7209e03a55fe6fba55a713c4cbfbd855f3", "wrong course")

    def read(path):
        return checked(ROOT / ".references" / course["repository"] / path, catalog[path])

    schedule = read("docs/Schedule/schedule.md").decode()
    hw = read("homework/hw1.py")
    require(sha(hw) == "8623a0f8d3dedaf6bf7705a3ac19bf87d3b181a9292dde18e74f616a2a214276", "hw1")
    events = json.loads(ANNOUNCEMENT.read_bytes())["correspondence"]["homework"]
    mapping = []
    for i, event in enumerate(events, 1):
        line, = [s for s in schedule.splitlines() if event["homework"] in s]
        slide, = re.findall(r"slides/chapter_[\w-]+\.ipynb", line)
        note = files[i + 1]
        require(slide in note and f"chapter_{i}-" in slide and event["chapter"] == i, slide)
        nb = json.loads(read(slide))
        mapping.append(dict(chapter=i, homework=event["homework"], slide=slide,
                            slide_blob=catalog[slide]["blob_sha"], cells=len(nb["cells"]),
                            schedule_video=re.search(r"BV\w+", line)[0],
                            note_video=re.search(r"BV\w+", note)[0],
                            homework_url_in_note=event["homework"] in note))
    require(len(events) == 6 and not any(row["homework_url_in_note"] for row in mapping), mapping)
    require([r["chapter"] for r in mapping if r["note_video"] != r["schedule_video"]] == [3, 4], mapping)
    names = []
    for n, (lo, hi) in enumerate(((121, 130), (395, 404)), 2):
        titles = re.findall(r"^### 第.题：(.*)$", files[n], re.M)
        earlier = [t[2:] for t in files[0].splitlines()[lo-1:hi] if t.startswith("- ")]
        names.append([a.removeprefix("输出 ").casefold() == b.casefold()
                      for a, b in zip(titles, earlier, strict=True)])
    require(names == [[True]*5]*2, names)
    shared = "https://hydro.ac/d/datawhale_p2s/p/P1013"
    require(all(shared in files[n] for n in (0, 3)), "P1013")
    return files, hw, dict(crosswalk=mapping, normalized_title_matches=names, shared_link=shared)


def blocks(text):
    return {text[:m.start()].count("\n") + 2: (m[2], textwrap.dedent(m[3]))
            for m in FENCE.finditer(text)}


def run(program, data="", trace=None):
    stream = io.StringIO(data + "\n" if data else "")
    out = io.StringIO()
    # The three answers calling eval only see literals. Replace it even for these
    # fixed inputs. The importer and interpreter are not a sandbox for unknown code.
    env = {"__name__": "__main__", "eval": ast.literal_eval}
    def read_line(prompt=""):
        print(prompt, end="")
        s = stream.readline()
        if not s:
            raise EOFError
        return s.removesuffix("\n")

    env["input"] = read_line
    with contextlib.redirect_stdout(out):
        if trace:
            sys.settrace(trace)
        try:
            exec(program, env)
        finally:
            if trace:
                sys.settrace(None)
    require(not stream.read(), "unused input")
    return out.getvalue()


def code(block, key):
    language, script = block
    require(language == "python", key)
    return compile(script, key, "exec")


def samples(files, fragments, programs):
    """Use the displayed sample strings, including line endings and alignment."""
    report = []
    adapted = []
    for n, sets in SOLUTIONS.items():
        starts = [i for i, s in enumerate(files[n].splitlines(), 1) if s.startswith("### 第")]
        require(len(starts) == 5, n)
        for q, lines in enumerate(sets, 1):
            key = f"{n}.{q}"
            programs[key] = [code(fragments[n][line], f"{key}@{line}") for line in lines]
            adapted.extend([f"{key}@{line}" for line in lines
                            if re.search(r"\beval\(", fragments[n][line][1])])
            fields = [(k, v.removesuffix("\n")) for k, (lang, v) in fragments[n].items()
                      if starts[q-1] < k < lines[0] and lang in {"none", "bash"}
                      and not (n == 6 and k == 489)]  # mislabelled Python template
            if key in ("2.1", "2.3"):
                fields.insert(0, (None, ""))
            if key == "2.4":
                require(not fields, "no sample for import this")
            require(len(fields) % 2 == 0 and (fields or key == "2.4"), key)
            row = dict(task=key, answer_lines=lines, examples=[])
            for (src, data), (dst, ref) in zip(fields[::2], fields[1::2], strict=True):
                expected = ref + "\n"
                results = []
                for j, program in enumerate(programs[key], 1):
                    actual = run(program, data)
                    state = "exact"
                    if actual != expected:
                        if key == "2.3" and actual == "\n" + expected + "\n":
                            state = "extra_blank_lines"
                        elif key == "6.1" and j == 1 and actual == "".join(
                                r + " \n" for r in expected.splitlines()):
                            state = "trailing_spaces"
                        else:
                            raise ValueError((key, j, src, dst, len(actual), len(expected)))
                    results.append(state)
                row["examples"].append(dict(input_line=src, output_line=dst, comparisons=results))
            report.append(row)
    require(adapted == ["3.1@78", "8.1@79", "8.5@434"], adapted)
    pairs = [e for row in report for e in row["examples"]]
    counts = collections.Counter(s for p in pairs for s in p["comparisons"])
    require(counts["extra_blank_lines"] == counts["trailing_spaces"] == 1, counts)
    return dict(question_count=len(report), variants=sum(map(len, programs.values())),
                sample_count=len(pairs), sample_results=counts, literal_only=adapted, rows=report)


def primes_through(limit):
    flags = bytearray([1]) * (limit + 1)
    flags[:2] = b"\x00\x00"
    for p in range(2, math.isqrt(limit)+1):
        if flags[p]:
            for k in range(p*p, limit+1, p):
                flags[k] = 0
    return [k for k, ok in enumerate(flags) if ok]


def probes(prog, fragments, hw):
    counts = collections.Counter()

    def test(task, data, expected):
        for program in prog[task]:
            got = run(program, str(data))
            require(got == str(expected) + "\n", (task, data, got[:35]))
            counts[task] += 1

    for v in ("-1.25", "-1.0", "0.125"):
        test("2.5", v, math.floor(float(v)))
        require(run(code(fragments[0][201], "tyut-floor"), v) == f"{math.floor(float(v))}\n", v)
    imports = [len(run(code(fragments[n][l], "import-this")).splitlines())
               for n, l in [(2, 192), (2, 192), (0, 151)]]
    require(imports[0] > 0 and imports[1:] == [0, 0], imports)
    for v, y in [("1+2j", True), ("True", True), ("'1'", False), ("None", False)]:
        test("3.1", v, y)
    for k in range(145):
        test("3.2", k, (k+11)//12)
    for r in range(1, 257):
        t = r*(r+1)//2
        test("3.3", r, t)
        test("3.4", t, r)
        test("3.4", t+1, r+1)
    for k in range(6):
        test("3.5", f"30102,{k}", [2, 0, 1, 0, 3, 0][k])

    r = 2**28
    witnesses = []
    ty_rows = code(fragments[0][443], "tyut-rows")
    for task, x, y in [("3.2", 12*2**53+1, 2**53+1), ("3.3", r+1, (r+1)*(r+2)//2),
                       ("3.4", r*(r+1)//2+1, r+1)]:
        actual = int(run(prog[task][0], str(x)))
        require(actual == y-1, (task, x, y, actual))
        if task == "3.4":
            require(int(run(ty_rows, str(x))) == actual, task)
        witnesses.append(dict(task=task, input=x, returned=actual, exact=y))
    digits = [prog["3.5"][0], code(fragments[0][487], "tyut-digits")]
    for program in digits:
        require(run(program, "789,1") == "8\n", "comma")
        try:
            run(program, "789 1")
        except SyntaxError:
            pass
        else:
            raise ValueError("space accepted")

    for x, y in [("0", "0.00"), ("2", "1.41"), ("0.25", "0.50")]:
        test("4.1", x, y)
    test("4.2", "-0.5", "0.25")
    for x in range(-16, 17):
        test("4.3", x, bool(x & 1))
    for x, y in itertools.product(range(-4, 5), repeat=2):
        test("4.4", f"{x},{y}", " ".join(map(str, sorted([x, y]))))
    src = ast.parse(hw)
    parts = [n for n in src.body if isinstance(n, ast.FunctionDef)
             and n.name in {"distance", "circlesIntersect"}]
    old = {"math": math}
    require([n.lineno for n in parts] == [30, 34, 40, 48], "legacy definitions")
    exec(compile(ast.Module(parts, []), "hw1:distance+circles", "exec"), old)
    circles = []
    for d in range(5):
        v = (0, 0, 2, d, 0, 1)
        disk = old["circlesIntersect"](*v)
        test("4.5", ",".join(map(str, v)), 1 <= d <= 3)
        require(disk == (d <= 3), d)
        circles.append(dict(centers=d, hw1=disk, both_notes_methods=1 <= d <= 3))

    for x in range(-1, 102):
        test("5.1", x, "error" if x in {-1, 101} else ("C"*60 + "B"*20 + "A"*21)[x])
    for x, a, b in itertools.product(range(1, 7), repeat=3):
        test("5.2", f"{x},{a},{b}", sorted([x, a, b])[1])
    for x, y in itertools.product(range(-3, 4), repeat=2):
        test("5.3", f"{x},{y}", max(abs(x), abs(y)) <= 1)
    for year in range(1582, 2021):
        test("5.4", year, calendar.isleap(year))
        if year >= 1583:
            for month in range(1, 13):
                test("5.5", f"{year},{month}", calendar.monthrange(year, month)[1])
    cet = code(fragments[5][536], "appendix")
    require(run(cet, "424") == "No\n" and run(cet, "500 430") == "Yes\n", "CET")
    try:
        run(cet, "430")
    except TypeError:
        pass
    else:
        raise ValueError("missing score")
    return dict(checks_by_variant_total=counts, this_stdout_lines=imports, integer_boundary=witnesses,
                digit_parsers={"comma_twice": 8, "space_twice": "SyntaxError"},
                circle_radii_2_1=circles, cet_single_430="TypeError")


def loops_and_final(prog, fragments):
    tally = collections.Counter()

    def test(task, data, expected):
        for p in prog[task]:
            got = run(p, data)
            require(got == str(expected) + "\n", (task, data[:30], got[:50]))
            tally[task] += 1

    for h, w in itertools.product(range(1, 5), repeat=2):
        ref = (" ".join("1" * w) + "\n") * h
        a, b = (run(p, f"{h},{w}") for p in prog["6.1"])
        require(a == ref.replace("\n", " \n") and b == ref, (h, w))
    for n in range(1001):
        test("6.2", str(n), int(str(n)[::-1]))
    for n in range(-1200, 1201):
        test("6.3", str(n), bool(re.search(r"(\d)\1", str(abs(n)))))
    primes = primes_through(11000)
    pals = [p for p in primes if str(p) == str(p)[::-1]]
    require(pals[20] == 10301, pals[:21])
    for j in range(21):
        test("6.4", str(j), pals[j])
    for a, b in itertools.product([1, 8, 9, 10, 37, 95, 101, 789, 9999], repeat=2):
        digits = zip(f"{a:04}", f"{b:04}", strict=True)
        test("6.5", f"{a},{b}", int("".join(str((int(i)+int(j)) % 10) for i, j in digits)))
    subscripts = {}
    for q in (4, 5):
        subscripts[q] = [sum(isinstance(n, ast.Subscript) for n in ast.walk(ast.parse(fragments[6][l][1])))
                         for l in SOLUTIONS[6][q-1]]
    require(subscripts == {4: [1, 0], 5: [2, 0]}, subscripts)
    for s, needle, pos in [("ababa", "aba", 1), ("aba", "ba", 2), ("b", "bb", None),
                           ("Aa", "a", 2), ("大模型", "模型", 2)]:
        test("7.1", f"{s},{needle}", f"The starting point of {s} is {pos}" if pos else "not found")
    test("7.2", "山,人人,ab", "T,T,F")
    test("7.2", "山, 人人, ab", "T,F,F")
    test("7.3", "甲乙,甲,丙", "乙甲丙")
    test("7.4", string.ascii_letters, string.ascii_uppercase + string.ascii_lowercase)
    outside = [run(p, "ß").rstrip("\n") for p in prog["7.4"]]
    require(outside == ["SS", "ß"], outside)
    test("7.5", "one  two three", "three two one")
    for a, b, c in itertools.product(range(0, 101, 10), repeat=3):
        test("8.1", f"{a} {b} {c}", (2*a + 3*b + 5*c)//10)
    for data, expected in (("0 59 1 0", "0 1"), ("0 0 24 0", "24 0"), ("0 60 2 0", "1 0")):
        test("8.2", data, expected)
    for totals in itertools.product((8, 9, 10), repeat=7):
        first = totals.index(max(totals)) + 1 if max(totals) > 8 else 0
        test("8.3", "\n".join(f"5 {n-5}" for n in totals), first)
    # Length <100. One observed letter can occur 98 times with one singleton.
    lookup = set(primes)
    for gap in range(98):
        test("8.4", "a"*(gap+1) + "b", f"Lucky Word\n{gap}" if gap in lookup else "No Answer\n0")
    test("8.4", "a"*99, "No Answer\n0")
    sums = []
    for n in range(4, 10001, 2):
        a = next(p for p in primes if p <= n//2 and n-p in lookup)
        sums.append(f"{n}={a}+{n-a}")
    test("8.5", "10000", "\n".join(sums))
    return dict(comparisons=tally, matrix_shape_pairs=16, ast_subscripts=subscripts,
                outside_ascii=outside, goldbach_lines=len(sums), last_palindromic_prime=pals[20])


def debug(fragments):
    stages, values = {}, []

    def capture(frame, event, arg):
        name = frame.f_code.co_filename
        line = frame.f_lineno
        if name == "word" and frame.f_code.co_name == "wordcount" and event == "line":
            field = {10: "text", 13: "text", 16: "words", 24: "word_counts"}.get(line)
            if field:
                stages[line] = frame.f_locals[field]
        if name == "add" and event == "line" and line in (3, 4, 5, 6, 11):
            values.append([line, frame.f_locals["result" if line == 11 else "sum"]])
        return capture

    raw = fragments[8][511]
    output = run(code(raw, "word"), trace=capture)
    src = next(n.value.value for n in ast.parse(raw[1]).body if isinstance(n, ast.Assign))
    clean = re.sub(r"[^a-zA-Z0-9\s]", " ", src)
    tokens = re.findall(r"[A-Za-z0-9]+", src.lower())
    freq = collections.Counter(tokens)
    require(stages == {10: clean, 13: clean.lower(), 16: tokens, 24: freq}, "word steps")
    require(ast.literal_eval(output) == freq, "output")
    focus = {k: freq[k] for k in ("it", "s", "its", "i", "got")}
    require(list(focus.values()) == [7, 3, 1, 4, 2], focus)
    output = run(code(fragments[8][592], "add"), trace=capture)
    require(values == [[3, 0], [4, 1], [5, 3], [6, 6], [11, None]], values)
    require([l.split()[-1] for l in output.splitlines()] == ["6", "None"], "printed vs returned")
    return dict(word_lines=list(stages), tokens=len(tokens), entries=len(freq), focus=focus,
                add_before_line=values, method="Python line events, not a GUI replay")


def compute():
    files, hw, mapping = inputs()
    fragments = {k: blocks(s) for k, s in files.items()}
    prog = {}
    result = dict(python=platform.python_version(),
                  checker=sha(HERE.read_bytes().replace(b"\r\n", b"\n")), **mapping)
    result["notes"] = samples(files, fragments, prog)
    result["boundaries"] = probes(prog, fragments, hw)
    result["loops_and_final"] = loops_and_final(prog, fragments)
    result["debug"] = debug(fragments)
    return result


if __name__ == "__main__":
    if sys.argv[1:] == ["--child"] and sys.flags.isolated:
        print(json.dumps(compute(), ensure_ascii=True))
    elif sys.argv[1:] in (["--write"], ["--replay"]):
        child = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(HERE), "--child"],
                               check=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, timeout=60)
        receipt = json.loads(child.stdout)
        path = HERE.with_suffix(".json")
        if sys.argv[1] == "--write":
            with path.open("x", encoding="utf-8", newline="\n") as out:
                out.write(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
        else:
            require(receipt == json.loads(path.read_bytes()), "different result or Python version")
        print(receipt["notes"]["sample_results"], receipt["debug"])
    else:
        raise SystemExit("use --write for initial capture or --replay to compare")
