"""Check the two actual retrieval lessons, without staging downloads."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

from part17_reader_zip import ROOT, digest, write

self = Path(__file__).resolve()
probe = self.with_suffix('.js')
ruler = import_module('ruler-preview-20261228')
http = ruler.http
paths = [
    "docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md",
    "docs/zh-cn/course/15-applications/traceable-index.md",
    "docs/.vitepress/theme/components/PairedPageHits.vue",
    "docs/.vitepress/theme/utils/paired-page-hits.mjs",
    "tests/paired-page-hits.test.mjs",
    "docs/.vitepress/theme/data/catalog.json"
]


def build(work):
    for name in paths[:2]:
        target = work / name[5:]
        target.parent.mkdir(exist_ok=True, parents=True)
        body = (ROOT / name).read_text('utf8').replace('../../../.vitepress/theme/', '../../../../docs/.vitepress/theme/')
        target.write_text(body, 'utf8')
    (work / 'public').mkdir()
    (work / 'public/favicon.svg').write_bytes((ROOT / 'docs/public/favicon.svg').read_bytes())
    theme = work / '.vitepress/theme'
    theme.mkdir(parents=True)
    config = ruler.CONFIG.replace('平均值复核', '对齐题号').replace('cleanUrls:true', 'cleanUrls:true,router:{prefetchLinks:false}')
    (theme.parent / 'config.mjs').write_text(config, 'utf8')
    entry = ruler.ENTRY.split('import ModeBoundaryLab')[0]
    entry += 'export default {extends:DefaultTheme}\n'
    (theme / 'index.js').write_text(entry, 'utf8')
    result = subprocess.run(['node', 'node_modules/vitepress/bin/vitepress.js', 'build', work.name],
                            cwd=ROOT, capture_output=True, timeout=220)
    if result.returncode:
        raise RuntimeError((result.stdout + result.stderr).decode('utf8', 'replace')[-1400:])


def run(work, cli):
    build(work)
    folder = work / 'output/playwright'
    folder.mkdir(parents=True)
    config = dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/', folder=folder.as_posix())
    config['rows'] = json.loads((ROOT / 'research/manifests/rag-chunk-order-20261228.json').read_bytes())['same_settings']
    script = work / 'check.js'
    script.write_text(probe.read_text('utf8').replace('__CONFIG__', json.dumps(config)), 'utf8')
    with http.serve(work, work / '.vitepress/dist'):
        visits = http.cli_run.exercise(str(cli), script)
    assert not visits['errors'] and len(visits['pages']) == 4, visits['errors']
    assert len(visits['states']) == 48
    print('browser checks passed', work.name, flush=True)
    return dict(files={name: digest(ROOT / name) for name in paths}, probe=digest(probe), script=digest(self),
                screens={name: digest(folder / name) for name in visits['screens']}, visits=visits,
                cli=subprocess.check_output(['node', str(cli), '--version']).decode().strip(),
                fixtureOnly=True, uploaded=False)


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='paired-check-', dir=ROOT) as folder:
        result = run(Path(folder), Path(sys.argv[1]).resolve(strict=True))
    assert not Path(folder).exists()
    if not self.with_suffix('.json').exists():
        write(self.with_suffix('.json'), dict(released=True, **result))
