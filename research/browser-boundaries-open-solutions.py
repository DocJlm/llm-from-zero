"""Open the six observed solution disclosures with real keyboard events."""
import argparse
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("driver", Path(__file__).with_name("browser-boundaries-driver.py"))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", required=True)
    parser.add_argument("--phase", required=True)
    args = parser.parse_args()

    def call(label, command, script=None):
        record, value = driver.call(args.exe, f"{args.phase}_{label}", command, script, emit=False)
        if record["exit_code"]:
            raise RuntimeError(record)
        return value

    before = call("closed_inventory", ["eval", "--stdin"],
                  Path("research/browser-boundaries-inventory.js").read_text(encoding="utf-8"))
    assert before["url"].split("#")[0].endswith("/15-applications/untrusted-data-and-permissions")
    assert len(before["answers"]) == 6
    for index in range(6):
        focused = call(f"answer_{index}_focus", ["eval", "--stdin"], f"""
(() => {{
 const detail = document.querySelectorAll('.vp-doc details:not(.diagram-source)')[{index}];
 const summary = detail.querySelector('summary');
 summary.scrollIntoView({{block:'center',behavior:'instant'}});
 summary.focus();
 return {{open:detail.open,focused:document.activeElement===summary,text:summary.textContent}};
}})()
""")
        assert focused["focused"]
        if focused["open"]:
            call(f"answer_{index}_close", ["press", "Space"])
        call(f"answer_{index}_open", ["press", "Space"])
    inventory = call("inventory", ["eval", "--stdin"],
                     Path("research/browser-boundaries-inventory.js").read_text(encoding="utf-8"))
    assert all(answer["open"] for answer in inventory["answers"])
    assert inventory["mathCount"] == 69 and inventory["displayMath"] == 18
    assert not inventory["badMath"] and not inventory["mathErrors"]
    print(json.dumps({"phase": args.phase, "answers_open": len(inventory["answers"]),
                      "math_count": inventory["mathCount"], "wide_containers": len(inventory["wide"]),
                      "root_overflow": inventory["rootWidth"] != inventory["rootScrollWidth"]}))


if __name__ == "__main__":
    main()
