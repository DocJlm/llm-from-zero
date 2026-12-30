"""Run the original prerequisite and related-link tests on the seventeen-part integrated build."""
from importlib import import_module
from unittest.mock import patch
from pathlib import Path
import sys
from part17_reader_zip import digest,read,write

site=import_module('reader-seventeen-20261230-site')
prior=import_module('reader-update-20261229-routes')
SELF=Path(__file__).resolve()


def run(work):
    with patch.object(prior,'site',site):
        prior.run(work)
    result=read(work/'routes.json')
    assert result['program']==digest(prior.SELF)==site.driver.latest['routes']['program']
    assert result['links']==site.driver.latest['routes']['links']
    assert result['goalHash']==site.driver.latest['routes']['goalHash']
    counts=list(result['groups'].values())[10:]
    assert sum(c['lessons'] for c in counts)==92 and sum(c['goals'] for c in counts)==523
    write(work/'routes.json',dict(result,entry=digest(SELF)))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run(site.driver.directory(sys.argv[1]))
