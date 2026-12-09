"""Repeat the historic link audit with the Pythia build and keep the earlier report intact."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import HERE, ROOT, read, write, digest

if __name__ == "__main__":
    assert __debug__
    build = read(HERE/"smollm-headers-build.json")
    assert build["exit"]==0
    links = import_module("production-links-20261209").check()
    links["build"] = build["commit"]
    links["runner"] = digest(Path(__file__))
    assert not links["sources_empty"]
    assert not links["mismatches"] and not links["unresolved_body_targets"], (
        links["mismatches"][:1], links["unresolved_body_targets"][:4])
    panels = read(HERE/"smollm-headers-panels.json")
    assert links["catalog"] == panels["catalog_sha256"]
    assert links["checked"]["source_entries"] == panels["panel_entries"] == 1980
    assert panels["panels"] == links["page_count"]-links["kinds"]["navigation"] == 498
    for part in ("count-model-parameters","checkpoint-observer"):
        file = ROOT/"docs/.vitepress/dist/zh-cn/labs"/(part+".html")
        assert "/labs/first-four-labs/first-four-labs.zip" in file.read_text("utf8")
    write(Path(__file__).with_suffix(".json"),links)
    print(links["checked"],links["body_local_links"],links["local_fragments"])
