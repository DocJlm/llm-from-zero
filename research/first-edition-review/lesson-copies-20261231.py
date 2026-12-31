"""Remove verified extra working copies from the sparse checkout, leaving Git history intact."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import re
import sys

copies=import_module('formal-copies-20261231')
SELF=Path(__file__).resolve()
PIN='3ae965f6d31eed116e8ce58e8e3290647ff530ca'
COUNT=4826
SIGNATURE='fb9520e758f2696bfda233a220ff3807c16bea583b0a806ec4ff6eb66ed8eef2'
BEGIN='# lesson-working-copies-20261231 '+SIGNATURE
END='# end-lesson-working-copies-20261231'


def eligible(path):
    folder=path.split('/')[1] if path.startswith('research/') else ''
    if '-formal-' in folder or folder in ('hunyuan-turbos-primary-v1','proof-population-core-v1','table-reader-font-v1'):return False
    if '..' in path or '//' in path:return False
    return bool(re.fullmatch(r'research/[a-zA-Z0-9_-]+-v[0-9]+/[a-zA-Z0-9_./-]+\.(log|stdout|stderr)',path)
            or re.fullmatch(r'research/reading/[-a-z0-9]+-course-candidate\.md',path)
            or re.fullmatch(r'research/first-edition-review/part16-conditional-diffusion/samples/[SZ]-[a-zA-Z0-9-]+/(plan\.json|report\.json|c[0-9]+s[0-9]+p[0-9]+/receipt\.json)',path))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    with patch.multiple(copies,SELF=SELF,COUNT=COUNT,SIGNATURE=SIGNATURE,PIN=PIN,
                        BEGIN=BEGIN,END=END,eligible=eligible),patch.object(copies.base,'PIN',PIN):
        copies.run(sys.argv[1])
