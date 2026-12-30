"""Keep the December lesson evidence in Git, with explicit restoration for directory-based checks."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import re
import sys

reader=import_module('part11-space-20261229')
CHART=Path(__file__).resolve().with_suffix('.txt')
PIN='d8cf8f225d65953db81fe4e80d548f2c21a3d820'
FINGERPRINT='86367eb5adec7eb46a3d4dad79fb46fa353b5c21f56cc9c2be871408212333b5'


def allowed(n):
    return bool(re.fullmatch(r'research/first-edition-review/part1[2-7][a-z]-goals-20261230-(?:site|labs)\.json',n))


def main(action):
    if not __debug__:raise ValueError('Enable assertions')
    if action not in ('check','open','close'):raise ValueError('choose check, open or close')
    assert sha256(CHART.read_bytes()).hexdigest()==FINGERPRINT
    assert len(CHART.read_text('utf8').splitlines())==146
    if action!='check':
        assert not reader.git('status','--porcelain','--untracked-files=normal')
    with patch.multiple(reader,CHART=CHART,allowed=allowed,PIN=PIN,MIN_BYTES=1,
                        START='# lesson-records-20261230 ',END='# end-lesson-records-20261230'):
        reader.run(action)


if __name__=='__main__':
    main(sys.argv[1])
