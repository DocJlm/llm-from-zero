"""Verify the exact cached versions and report only the pages inspected."""
import fitz
from paper_inputs_20261228 import ROOT,read,verified,digest


def records(value):
    if isinstance(value,dict):
        if value.get('sha256') and value.get('path'):yield value
        for item in value.values():yield from records(item)
    elif isinstance(value,list):
        for item in value:yield from records(item)


def source(manifest,filename):
    path=ROOT/'research/manifests'/(manifest+'.json')
    entries=[x for x in records(read(path)) if x['path'].replace('\\','/').endswith('/'+filename)]
    assert entries and len({(x['path'],x['sha256']) for x in entries})==1,filename
    return verified(entries[0]['path'],entries[0]['sha256'])


def inspect(manifest,filename,locators):
    p=source(manifest,filename)
    with fitz.open(p) as d:
        for n,phrases in locators.items():
            assert 0<n<=len(d) and phrases
            body=' '.join(d[n-1].get_text().lower().split())
            for term in phrases:assert term.lower() in body,(p.name,n,term)
        return dict(file=p.relative_to(ROOT).as_posix(),sha256=digest(p),pages=len(d),checked=sorted(locators))


def identity():
    from pathlib import Path
    return digest(Path(__file__))
