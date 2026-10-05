"""Adapt navigation to the new chapter; the search ref must come from a live snapshot."""
from pathlib import Path

root=Path(__file__).resolve().parents[1]
text=(root/"research/browser-index-navigation.py").read_text(encoding="utf-8")
for a,b in [
    ("browser-index","browser-sparse"),
    ('args = parser.parse_args()','parser.add_argument("--result-ref", required=True)\nargs = parser.parse_args()'),
    ('TITLE = "把资料做成能更新、能追溯的索引"','TITLE = "先做一个不用神经网络的检索器"'),
    ('TARGET = "/15-applications/traceable-index"','TARGET = "/15-applications/lexical-retrieval"'),
    ('# @e5 is the exact title result in the immediately preceding search_results_snapshot.',
     '# Caller provides the exact title option ref from the immediately preceding live search snapshot.'),
    ('["click", "@e5"]','["click", args.result_ref]'),
    ('"/limited-tools"','"/traceable-index"'),
    ('"/15-applications/limited-tools"','"/15-applications/traceable-index"'),
]:
    assert a in text,a
    text=text.replace(a,b)
with (root/"research/browser-sparse-navigation.py").open("xb") as stream:
    stream.write(text.encode("utf-8"))
print("Prepared navigation; no stale search ref selected.")
