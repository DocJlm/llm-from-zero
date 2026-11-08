"""Check file identity and cell counts separately from human reading claims."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
inventory = json.loads((HERE / "notebooks.json").read_bytes())
pattern = re.compile(r"(?:全部|完整)\s*(\d+)\s*(?:个)?\s*(?:cells?\b|单元)", re.I)
rows = []
for item in inventory["rows"]:
    path = ROOT / ".references" / item["repository"] / item["path"]
    result = {key:item[key] for key in ("repository","commit","path","blob_sha")}
    if not path.is_file():
        result["identity"] = "local_path_missing"
        rows.append(result)
        continue
    data = path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    result["identity"] = "match" if blob == item["blob_sha"] else "hash_mismatch"
    if result["identity"] == "match":
        try:
            notebook = json.loads(data.decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            result["parse_error"] = str(error)
            rows.append(result)
            continue
        cells = notebook.get("cells")
        if cells is None:
            cells = [cell for sheet in notebook["worksheets"] for cell in sheet["cells"]]
        result["cell_count"] = len(cells)
        result["cell_types"] = dict(Counter(cell["cell_type"] for cell in cells))
        result["cells_with_saved_outputs"] = sum(bool(cell.get("outputs")) for cell in cells)
        result["declared_total_checks"] = []
        for record in item["records"]:
            if record["status"] != "full_text_read" or not isinstance(record["scope"], str):
                continue
            match = pattern.search(record["scope"])
            if match:
                count = int(match.group(1))
                result["declared_total_checks"].append({
                    "ledger": record["ledger"], "line": record["line"], "declared": count,
                    "matches": count == len(cells),
                })
    rows.append(result)
result = {
    "date":"2026-11-08", "identity":dict(Counter(r["identity"] for r in rows)),
    "exact_count_comparisons":sum(len(r.get("declared_total_checks", [])) for r in rows),
    "source_parse_errors":[{k:r[k] for k in ("repository","path","parse_error")} for r in rows if "parse_error" in r],
    "flagged_for_manual_interpretation":[
        {**{k:r[k] for k in ("repository","path","cell_count")}, **entry}
        for r in rows for entry in r.get("declared_total_checks", []) if not entry["matches"]
    ],
    "scope":"Git blob identity and saved cell structure. Phrase extraction is conservative and can confuse a subset with a total; flags require reading the original scope.",
    "new_reading_credit":0, "rows":rows,
}
(HERE/"cell-evidence.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({k:v for k,v in result.items() if k not in ("scope","rows")},ensure_ascii=False))
