"""Measure real ArrowRight movement of currently observed overflow containers."""
import argparse
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("browser_driver", Path(__file__).with_name("browser-boundaries-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", required=True)
    parser.add_argument("--phase", required=True)
    args = parser.parse_args()
    output = Path(f"research/application-boundaries-scroll-{args.phase}.json")
    if output.exists():
        raise FileExistsError(output)

    def run(label, command, script=None):
        record, value = driver.call(args.exe, args.phase + "_" + label, command, script, emit=False)
        if record["exit_code"]:
            raise RuntimeError(record)
        return value

    inventory = run("scroll_inventory", ["eval", "--stdin"],
                    Path("research/browser-boundaries-inventory.js").read_text(encoding="utf-8"))
    if not inventory["url"].split("#")[0].endswith("/15-applications/untrusted-data-and-permissions"):
        raise ValueError("Wrong chapter; do not reuse its scroll checks for 1513")
    rows = []
    for observed in inventory["wide"]:
        index = observed["index"]
        before = run(f"wide_{index}_focus", ["eval", "--stdin"], f"""
(() => {{
 const el = document.querySelectorAll('.vp-doc table, .vp-doc pre, .vp-doc .katex-display, .vp-doc .diagram-scroll')[{index}];
 if (!el || el.scrollWidth <= el.clientWidth + 1) throw Error('Observed overflow no longer exists');
 el.scrollLeft = 0;
 el.scrollIntoView({{block:'center',behavior:'instant'}});
 el.focus();
 return {{left:el.scrollLeft,focused:document.activeElement===el,
          tag:el.tagName,width:el.clientWidth,scrollWidth:el.scrollWidth}};
}})()
""")
        run(f"wide_{index}_arrow", ["press", "ArrowRight"])
        after = run(f"wide_{index}_measure", ["eval", "--stdin"], f"""
(() => {{
 const el = document.querySelectorAll('.vp-doc table, .vp-doc pre, .vp-doc .katex-display, .vp-doc .diagram-scroll')[{index}];
 return {{left:el.scrollLeft,focused:document.activeElement===el}};
}})()
""")
        rows.append({"index": index, "observed": observed, "before": before,
                     "after": after, "moved": after["left"] > before["left"]})
        # Restore horizontal position only after the native movement is measured.
        run(f"wide_{index}_restore", ["eval", "--stdin"],
            f"document.querySelectorAll('.vp-doc table, .vp-doc pre, .vp-doc .katex-display, .vp-doc .diagram-scroll')[{index}].scrollLeft = 0")
    result = {"phase": args.phase, "url": inventory["url"], "title": inventory["title"],
              "viewport": inventory["viewport"],
              "root_overflow": inventory["rootScrollWidth"] > inventory["rootWidth"],
              "containers": rows,
              "all_moved": all(r["before"]["focused"] and r["moved"] for r in rows)}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"phase": args.phase, "containers": len(rows),
                      "all_moved": result["all_moved"],
                      "failed_indices": [r["index"] for r in rows if not r["moved"]]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
