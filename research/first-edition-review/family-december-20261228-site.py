"""Check three actual articles and the model directory, without staging downloads."""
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
    "docs/zh-cn/models/glm53.md",
    "docs/zh-cn/models/hunyuan-hy4.md",
    "docs/zh-cn/models/meta-muse.md",
    "docs/zh-cn/models/index.md",
    "docs/zh-cn/labs/index-pool.md",
    "docs/zh-cn/labs/index-reuse.md",
    "docs/zh-cn/resources/memory-ledger.md",
    "docs/.vitepress/theme/components/AttentionEntries.vue",
    "docs/.vitepress/theme/utils/attention-entries.mjs",
    "docs/.vitepress/theme/data/catalog.json",
    "docs/.vitepress/theme/components/ContentDirectory.vue",
    "docs/.vitepress/theme/data/reader-catalog.data.js",
    "tests/attention-entries.test.mjs"
]
components = ['IndexPoolLab', 'Hy4IndexPathLab', 'Hy4FourStreamsLab', 'ContentDirectory']


def build(work):
    for name in paths[:4]:
        target = work / name[5:]
        target.parent.mkdir(exist_ok=True, parents=True)
        body = (ROOT / name).read_text('utf8').replace('../../.vitepress/theme/components/AttentionEntries.vue',
                                                       '../../../docs/.vitepress/theme/components/AttentionEntries.vue')
        target.write_text(body, 'utf8')
    (work / 'public').mkdir()
    (work / 'public/favicon.svg').write_bytes((ROOT / 'docs/public/favicon.svg').read_bytes())
    theme = work / '.vitepress/theme'
    theme.mkdir(parents=True)
    config = ruler.CONFIG.replace('平均值复核', '模型家族').replace('cleanUrls:true', 'cleanUrls:true,router:{prefetchLinks:false}')
    (theme.parent / 'config.mjs').write_text(config, 'utf8')
    entry = ruler.ENTRY.split('import ModeBoundaryLab')[0]
    for name in components:
        entry += f"import {name} from '../../../docs/.vitepress/theme/components/{name}.vue'\n"
    entry += 'export default {extends:DefaultTheme,enhanceApp({app}) {\n'
    entry += ''.join(f"  app.component('{n}',{n})\n" for n in components) + '}}\n'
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
    script = work / 'check.js'
    script.write_text(probe.read_text('utf8').replace('__CONFIG__', json.dumps(config)), 'utf8')
    with http.serve(work, work / '.vitepress/dist'):
        visits = http.cli_run.exercise(str(cli), script)
    assert not visits['errors'] and len(visits['pages']) == 12, visits['errors']
    assert len(visits['counts']) == 36 and len(visits['weights']) == 16
    print('browser checks passed', work.name, flush=True)
    return dict(files={name: digest(ROOT / name) for name in paths}, probe=digest(probe), script=digest(self),
                screens={name: digest(folder / name) for name in visits['screens']}, visits=visits,
                cli=subprocess.check_output(['node', str(cli), '--version']).decode().strip(),
                fixtureOnly=True, uploaded=False)


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='family-check-', dir=ROOT) as folder:
        result = run(Path(folder), Path(sys.argv[1]).resolve(strict=True))
    assert not Path(folder).exists()
    if not self.with_suffix('.json').exists():
        write(self.with_suffix('.json'), dict(released=True, **result))
