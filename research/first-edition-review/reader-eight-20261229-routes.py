"""Run the original prerequisite and related-link tests on the eight-part integrated build."""
from importlib import import_module
from unittest.mock import patch
from pathlib import Path
import sys
from part17_reader_zip import digest,read,write

site=import_module('reader-eight-20261229-site')
prior=import_module('reader-update-20261229-routes')
SELF=Path(__file__).resolve()


def run(work):
    with patch.object(prior,'site',site):
        prior.run(work)
    result=read(work/'routes.json')
    assert result['program']==digest(prior.SELF)==site.driver.record['routes']['program']
    assert result['links']==site.driver.record['routes']['links']
    assert result['goalHash']==site.driver.record['routes']['goalHash']
    counts=list(result['groups'].values())[:8]
    assert sum(c['lessons'] for c in counts)==67 and sum(c['goals'] for c in counts)==294
    write(work/'routes.json',dict(result,entry=digest(SELF)))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run(site.driver.directory(sys.argv[1]))
