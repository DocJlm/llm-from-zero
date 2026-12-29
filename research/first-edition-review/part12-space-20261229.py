"""Reversible sparse checkout of old author review evidence. This is not a deletion from Git."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import re
import sys

reader=import_module('part11-space-20261229')
CHART=Path(__file__).resolve().with_suffix('.txt')
PIN='b6dc449a639ca629bde0517549bd2cd0b867dfe8'
ROOT=reader.ROOT


def allowed(n):
    if '2026122' in n or '..' in n or '//' in n:return False
    return bool(re.fullmatch(
        r'(?:output/playwright/[-a-zA-Z0-9_./]+\.(?:log|txt|json|jpg|webp)'
        r'|research/first-edition-review/part1[567]-[a-zA-Z0-9_-]+/[-a-zA-Z0-9_./]+\.(?:json|jsonl|txt|npz|csv)'
        r'|research/evidence-assistant-(?:install-)?browser-v1/workspace-(?:after-browser|final)/app\.sqlite3)',n))


def main(action):
    if not __debug__:raise ValueError('Enable assertions')
    if action in ('close','open'):
        assert not reader.git('status','--porcelain','--untracked-files=normal')
        for n in CHART.read_text('utf8').splitlines():
            if n.endswith('.sqlite3'):
                assert not list((ROOT/n).parent.glob('app.sqlite3-*'))
    with patch.multiple(reader,CHART=CHART,allowed=allowed,PIN=PIN,MIN_BYTES=16384,
                        START='# old-site-evidence-v1 ',END='# end-old-site-evidence-v1'):
        reader.run(action)


if __name__=='__main__':
    main(sys.argv[1])
