"""Compare displayed plot marks at two sizes in Chromium, with labels hidden only for that comparison."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

SELF = Path(__file__).resolve()
SOURCE = import_module('plot-labels-20261227')
HTTP = import_module('lab-directory-20261226').qa.page_check.http
SCRIPT = SELF.with_name('plot-labels-20261227-browser.js')


def check(work, result):
    assert result['errors'] == []
    plots = json.loads(SOURCE.SELF.with_suffix('.json').read_bytes())['plots']
    assert {(v['file'], v['width']) for v in result['rows']} == {(p, w) for p in plots for w in (320, 960)}
    assert len(result['rows']) == 42
    for v in result['rows']:
        assert v['selected'] and v['checkMarks'] and v['labels'] == plots[v['file']]['labels']
        assert not v['overlap'] and not v['outside']
        raw = (SOURCE.ROOT / SOURCE.WEB / v['file']).read_bytes()
        assert SOURCE.sha(raw) == plots[v['file']]['output']
        assert (work / 'check' / v['file']).read_bytes() == raw
        assert SOURCE.sha((work / 'check/before' / v['file']).read_bytes()) == plots[v['file']]['original']
        v['screenshot'] = SOURCE.sha((work / v['picture']).read_bytes())
    result.update(program=SOURCE.sha(SCRIPT.read_bytes()), plots=SOURCE.sha(SOURCE.SELF.with_suffix('.json').read_bytes()))
    return result


def run(cli):
    with TemporaryDirectory(prefix='chart-labels-') as tmp:
        work = Path(tmp)
        paths = json.loads(SOURCE.SELF.with_suffix('.json').read_bytes())['plots']
        for path in paths:
            key = SOURCE.WEB + path
            for prefix, raw in [('before', SOURCE.before(key)), ('', (SOURCE.ROOT/key).read_bytes())]:
                out = work/'check'/prefix/path
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(raw)
        script = work/'run.js'
        cfg = dict(base=f'http://127.0.0.1:{HTTP.PORT}/llm-from-zero/', folder=work.as_posix(), plots=paths)
        script.write_text(SCRIPT.read_text('utf8').replace('__CONFIG__', json.dumps(cfg)), 'utf8')
        with HTTP.serve(work, work/'check'):
            result = check(work, HTTP.cli_run.exercise(str(cli), script))
    assert not work.exists()
    return result


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    report = run(Path(sys.argv[1]).resolve(strict=True))
    saved = SELF.with_suffix('.json')
    if not saved.exists():
        saved.write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    # Font rasterization can differ across operating systems. Compare all the other fields.
    verified = json.loads(saved.read_bytes())
    for item in [report, verified]:
        for row in item['rows']:
            row.pop('screenshot')
    assert verified == report
    print(len(report['rows']), 'comparisons passed, temporary charts removed')
