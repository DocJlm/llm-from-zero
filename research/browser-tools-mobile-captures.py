"""Capture the already inspected table and formula containers at mobile width."""
import argparse
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-tools-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", required=True)
    args = parser.parse_args()
    for name, index, tag in [("table", 6, "TABLE"), ("formula", 29, "SPAN")]:
        record, value = driver.call(args.exe, f"mobile_{name}_position", ["eval", "--stdin"], f"""
(() => {{
 const el = document.querySelectorAll('.vp-doc table, .vp-doc pre, .vp-doc .katex-display')[{index}];
 if (el?.tagName !== '{tag}' || innerWidth !== 390) throw Error('Observed mobile target changed');
 el.scrollIntoView({{block:'center',behavior:'instant'}});
 return {{tag:el.tagName,width:el.clientWidth,scrollWidth:el.scrollWidth,text:el.textContent}};
}})()
""", emit=False)
        if record["exit_code"]:
            raise RuntimeError(record)
        record, _ = driver.call(args.exe, f"mobile_{name}_screenshot",
                               ["screenshot", f"research/screenshots/application-tools-mobile-{name}.png"], emit=False)
        if record["exit_code"]:
            raise RuntimeError(record)
    print("Captured observed mobile table and formula.")


if __name__ == "__main__":
    main()
