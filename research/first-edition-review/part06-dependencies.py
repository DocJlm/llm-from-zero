"""Recheck the six course entry points and replay the sixth-part archive on CPU."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import torch

from part17_reader_zip import HERE, ROOT, read, write, digest

prior = import_module("parts05-06-replay")


def declarations():
    files = list((ROOT / "docs/zh-cn").rglob("*.md"))
    catalog = {}
    for file in files:
        raw = file.read_text(encoding="utf8")
        if match := re.match(r"---\n(?:[^\n]*\n)*?id: ([\w-]+)\n", raw):
            assert match[1] not in catalog
            catalog[match[1]] = file
    entries = []
    for file in sorted((ROOT / "docs/zh-cn/course/06-transformer").glob("*.md")):
        _, meta, article = file.read_text(encoding="utf8").split("---", 2)
        number = int(re.search(r"^order: (\d+)$", meta, re.M)[1])
        prerequisites = meta.split("prerequisites:\n", 1)[1].split("\nrelated:", 1)[0]
        edges = re.findall(r"  - id: ([\w-]+)\n    title: [^\n]+\n    link: (\S+)", prerequisites)
        assert edges and len(edges) == prerequisites.count("  - id: ")
        for target_id, route in edges:
            parent = ROOT / "docs" if route.startswith("/") else file.parent
            assert (parent / (route.lstrip("/") + ".md")).resolve() == catalog[target_id].resolve()
        goals = re.search(r"^goals:\n((?:  - [^\n]+\n)+)", meta, re.M)[1]
        entries.append(dict(order=number, file=file.relative_to(ROOT).as_posix(), sha256=digest(file),
                            prerequisites=[k for k, _ in edges], goals=goals.count("  - "),
                            exercises=len(re.findall(r"^### \d+\.", article, re.M))))
    entries.sort(key=lambda r: r["order"])
    assert [e["order"] for e in entries] == list(range(601, 607))
    assert all(e["goals"] and e["exercises"] == 6 for e in entries)
    return entries


def loss_mask(decoder):
    decoder.configure_cpu()
    model = decoder.TinyDecoder().eval()
    ids, targets = decoder.make_batch()
    scored = targets.clone()
    scored[0, 2:] = -100
    with torch.no_grad():
        logits = model(ids)
        batched = decoder.language_loss(logits, scored)
        left = decoder.language_loss(model(ids[:1, :2]), targets[:1, :2])
        right = decoder.language_loss(model(ids[1:]), targets[1:])
        independent = (2 * left + 4 * right) / 6
        torch.testing.assert_close(batched, independent, atol=1e-12, rtol=0)
        suffix_changed = ids.clone()
        suffix_changed[0, 2:] = 5
        new_loss = decoder.language_loss(model(suffix_changed), scored)
        torch.testing.assert_close(new_loss, batched, atol=1e-12, rtol=0)
        interior = targets.clone()
        interior[0, 1] = -100
        original = decoder.language_loss(logits, interior)
        changed = ids.clone()
        changed[0, 1] = 5
        modified = model(changed)
        delta = float((modified[0, 2:] - logits[0, 2:]).abs().max())
        assert delta > 1e-6 and not torch.allclose(original, decoder.language_loss(modified, interior))
        assert (modified[0, :1] - logits[0, :1]).abs().max().item() == 0
        return dict(valid_targets=[2, 4], batched_nll=batched.item(), per_example=[left.item(), right.item()],
                    weighted_nll=independent.item(), equal_weight_nll=((left + right) / 2).item(),
                    changed_unscored_suffix_nll=new_loss.item(), interior_ignored_targets=7,
                    interior_before=original.item(), interior_after=decoder.language_loss(modified, interior).item(),
                    max_later_logit_change=delta)


def check(path=None, inspect_run=None):
    entries = declarations()
    archive = read(HERE / "parts05-06-bundles.json")[1]
    if path is None:
        path = ROOT / archive["path"]
    assert digest(path) == archive["sha256"]
    with TemporaryDirectory() as tmp, ZipFile(path) as z:
        assert z.testzip() is None
        assert sorted(z.namelist()) == sorted(path.stem + "/" + name for name in archive["members"])
        for name, expected in archive["members"].items():
            assert sha256(z.read(path.stem + "/" + name)).hexdigest() == expected
            if name.startswith("labs/"):
                assert digest(ROOT / name) == expected, name
        z.extractall(tmp)
        folder = Path(tmp) / path.stem
        labs, reports = prior.verify_labs(folder)
        assert [l["checks"] for l in labs] == [22, 26, 24]
        listings = prior.verify_listings(folder, 6)
        assert [len(row["runs"]) for row in listings] == [1, 1, 1, 2, 1, 2]
        checks = prior.check_transformer(folder, reports)
        fragments = prior.decoder_fragments(folder)
        import decoder
        assert Path(decoder.__file__).resolve().is_relative_to(folder.resolve())
        mask = loss_mask(decoder)
        if inspect_run is not None:
            inspect_run(folder, reports, decoder)
    return dict(python=sys.version.split()[0], torch=str(torch.__version__), device="cpu", archive=archive["sha256"],
                members=len(archive["members"]), chapters=entries, lab_replays=labs, listings=listings,
                original_checks=checks, decoder_fragments=fragments, loss_mask=mask)


if __name__ == "__main__":
    result = check()
    write(HERE / "part06-dependencies.json", result)
    print(result["python"], result["torch"], [len(r["prerequisites"]) for r in result["chapters"]], result["loss_mask"])
