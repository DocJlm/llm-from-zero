"""Exercise the version links and downloads in a real local Pages split, without publishing assets."""
from importlib import import_module
from pathlib import Path
import json
import os
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

stage = import_module('physical-stage-20261214')
local = import_module('physical-http-20261214')
PIN='3831ecf3b52b1ee23c3a33fe36fc826d2e1327fd'


def verify(work, cli):
    part, = work.glob('pages-*')
    build, receipt, transport, visit = [read(work/key) for key in
        ('build.json','package/receipt.json','transport.json','http.json')]
    assert PIN == receipt['commit'] == build['source'] == visit['source']
    assert not receipt['uploaded'] and receipt['rehearsal']
    assert transport['prepared'] == receipt
    assert receipt['manifest_sha256'] == digest(part/'manifest.json') == build['manifest']
    assert receipt['tree_deployed'] == visit['artifacts'] == transport['read_back']
    assert visit['routes']['checks']+visit['additional']['files'] == visit['artifacts']['files']
    assert sum(visit['routes']['bytes'].values())+visit['additional']['bytes'] == visit['artifacts']['bytes']
    assert not visit['routes']['online'] and not visit['browser']['errors']
    assert build['driver'] == digest(Path(stage.__file__))
    assert transport['tests'] == 19 and transport['local_http_responses'] == 30
    assert visit['browser_cli'] == digest(cli)
    data = read(HERE/'lab122-reader-revision-20261214.json')
    versions = (part/'pages/notices/reader-versions.txt')
    assert digest(versions) == digest(ROOT/'docs/public/notices/reader-versions.txt')
    row, = [r for r in read(part/'manifest.json')['release'] if r['name']=='capability-project-v2.zip']
    assert row['sha256'] == data['archive'] == digest(part/'release'/row['name'])
    assert not (part/'pages'/row['path']).exists()
    options = dict(base=f'http://127.0.0.1:{local.PORT}/llm-from-zero/',work=work.as_posix(),
                   release=row['url'],original=data['source'],current=data['archive'])
    program = Path(__file__).with_suffix('.js')
    test = work/'download.js'
    test.write_text(program.read_text('utf8').replace('__CONFIG__',json.dumps(options)),encoding='utf8')
    os.environ['NO_PROXY']='127.0.0.1,localhost'
    with local.serve(work,part/'pages'):
        output = local.cli_run.exercise(str(cli),test)
    if output['errors']:
        print('Browser events',output['errors'][:5],flush=True)
    assert not output['errors'] and [c['width'] for c in output['checks']] == [320,1280]
    expected = digest(ROOT/'docs/public/labs/answer-pairs/answer-pairs.zip')
    for case in output['checks']:
        w = case['width']
        assert case['count']==16 and case['release_links']==2
        assert digest(work/f'answer-pairs-{w}.zip') == expected
        case.update(download_sha256=expected, paragraph=digest(work/f'versions-{w}.png'))
    record = dict(build=build,transport=transport,visit=visit,checks=output,versions=digest(versions),
                  verified_local_attachment=row['sha256'],script=digest(Path(__file__)),program=digest(program),
                  local_only=True,external_release_clicked=False,uploaded=False)
    write(work/'download-result.json',record)
    print('Verified',len(output['checks']),'widths, SHA256',expected)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    stage.REV=PIN
    if sys.argv[1]=='build':
        stage.build(Path(sys.argv[2]).resolve())
    elif sys.argv[1]=='verify':
        verify(Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve())
    else:
        raise ValueError('Use build or verify')
