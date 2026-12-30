"""Reversible sparse checkout of Lab123 pre-edit log copies. This is not a deletion from Git."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import re
import sys

reader=import_module('part11-space-20261229')
CHART=Path(__file__).resolve().with_suffix('.txt')
PIN='fa6e2525283070427081b2a1b59af3b665662d60'
ROOT=reader.ROOT


def allowed(n):
    return bool(re.fullmatch(
        r'labs/123-assistant-research/results/(?:batch-|controller-|processor-|resource-|state-)?'
        r'maintenance-v1/(?:HANDOFF|implementation-log)\.md\.before',n))


def main(action):
    if not __debug__:raise ValueError('Enable assertions')
    from hashlib import sha256
    assert action in ('check','open','close')
    assert sha256(CHART.read_bytes()).hexdigest()=='9671dd0325fcd01ae74c47a7999553850bb2a09c29482b6893369acdb94f910c'
    assert len(CHART.read_text('utf8').splitlines())==12
    if action in ('close','open'):
        assert not reader.git('status','--porcelain','--untracked-files=normal')
    with patch.multiple(reader,CHART=CHART,allowed=allowed,PIN=PIN,MIN_BYTES=32768,
                        START='# lab123-before-notes-v1 ',END='# end-lab123-before-notes-v1'):
        reader.run(action)


if __name__=='__main__':
    main(sys.argv[1])
