"""Reversible sparse checkout of old maintenance snapshots. This is not a deletion from Git."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import re
import sys

reader=import_module('part11-space-20261229')
CHART=Path(__file__).resolve().with_suffix('.txt')
PIN='5c6673708c7207146d3131cf0872b852947f407b'
ROOT=reader.ROOT


def allowed(n):
    return '..' not in n and '//' not in n and bool(re.fullmatch(
        r'research/[A-Za-z0-9_-]+/before-(?:[A-Za-z0-9_./-]+/)?'
        r'(?:implementation-log|HANDOFF|first-edition-remaining-20261021)\.md',n))


def main(action):
    if not __debug__:raise ValueError('Enable assertions')
    from hashlib import sha256
    assert action in ('check','open','close')
    assert sha256(CHART.read_bytes()).hexdigest()=='e96d98236d12d64b919ad5aa68886c1bfd449636a558921ada09a89b4c2c82cf'
    assert len(CHART.read_text('utf8').splitlines())==17
    if action in ('close','open'):
        assert not reader.git('status','--porcelain','--untracked-files=normal')
    with patch.multiple(reader,CHART=CHART,allowed=allowed,PIN=PIN,MIN_BYTES=32768,
                        START='# prior-maintenance-notes-v1 ',END='# end-prior-maintenance-notes-v1'):
        reader.run(action)


if __name__=='__main__':
    main(sys.argv[1])
