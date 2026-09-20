"""Freeze the complete author handoff without rewriting previous numerical/design records."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"research/reading/kl-course-freeze.json"
PRODUCTS=["labs/60-policy-divergence/README.md","research/reading/kl-course-1104.md",
          "research/kl-course-chapter-check.py","research/kl-course-math-check.mjs",
          "research/reading/kl-course-chapter-check-v1.json","research/reading/kl-course-math-check-v1.json",
          "research/reading/kl-course-author-review.md","research/reading/kl-course-handoff.md",
          "research/kl-course-freeze.py"]
PACKAGES=[("research/reading/kl-course-lab60-numerical-freeze.json",
           "810624f2ed3a0f9c1661a790525d642adce8c4fa1e07c0522f0a70e73d1d2391",45),
          ("research/reading/kl-course-design-freeze.json",
           "b909ba0533759e7180043459152ff15118888a4f304aef5594246f2b3127c423",6)]


def identity(relative):
    b=(ROOT/relative).read_bytes()
    return {"path":relative,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def verify_item(item):
    if identity(item["path"])!=item:
        raise ValueError("changed: "+item["path"])


def inspect_packages():
    result=[]
    for path,digest,count in PACKAGES:
        item=identity(path)
        if item["sha256"]!=digest:
            raise ValueError("prior freeze changed: "+path)
        package=json.loads((ROOT/path).read_text(encoding="utf-8"))
        if len(package["products"])!=count:
            raise ValueError("prior product count changed")
        for product in package["products"]:
            verify_item(product)
        result.append({"manifest":item,"product_count":count})
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    packages=inspect_packages()
    if args.verify:
        manifest=json.loads(OUT.read_text(encoding="utf-8"))
        if manifest["prior_packages"]!=packages or [x["path"] for x in manifest["products"]]!=PRODUCTS:
            raise ValueError("handoff composition changed")
        for item in manifest["products"]:
            verify_item(item)
    else:
        manifest={"schema":"kl-course-author-freeze-v1","status":"author_checked_pending_root_integration",
                  "products":[identity(p) for p in PRODUCTS],"prior_packages":packages,
                  "scope":{"chapter_id":"course-controlling-policy-changes","order":1104,
                           "rendered_formulas":81,"answers":6,"complete_python_blocks":1,
                           "lab_distinct_checks":39,"lab_equivalent_runs":2,
                           "lab_autograd_calls":30,"chapter_autograd_calls":4,
                           "author_autograd_calls_total":34,"distinct_difference_coordinates":6,
                           "training_or_random_sampling":False,"browser_acceptance":False}}
        with OUT.open("x",encoding="utf-8",newline="\n") as handle:
            handle.write(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"status":"verified" if args.verify else "created",
                      "new_products":len(manifest["products"]),"numerical_package_products":45,
                      "design_package_products":6,"freeze":identity(OUT.relative_to(ROOT).as_posix())}))


if __name__=="__main__":
    main()
