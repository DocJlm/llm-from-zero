"""Read, leave and reopen one of the updated lessons through the real library and search UI."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
from part17_reader_zip import ROOT, HERE, digest, write, read

SELF = Path(__file__).resolve()
probe = HERE/'reader-paired-20261228-landing.js'
prior = import_module('chunk-order-20261228-site')
http = prior.http
docs = [*prior.paths[:2], 'docs/zh-cn/reading.md']
theme = 'docs/.vitepress/theme/'
components = ['docs/.vitepress/config.mjs']+[theme+f for f in ['Layout.vue','components/ReadingProgress.vue','components/ReadingLibrary.vue',
                               'utils/readingPosition.js','utils/readingBookmark.js','utils/readingLibrary.js',
                               'data/catalog.json','data/reader-catalog.data.js']]
config = """import { defineConfig } from 'vitepress'
import book from '../../docs/.vitepress/config.mjs'
export default defineConfig({
  title:book.title,base:book.base,lang:book.lang,cleanUrls:true,ignoreDeadLinks:true,
  scrollOffset:book.scrollOffset,router:book.router,markdown:book.markdown,themeConfig:book.themeConfig,vue:book.vue,
  head:[['link',{rel:'icon',type:'image/svg+xml',href:'/llm-from-zero/favicon.svg'}]]
})
"""
entry = prior.ruler.ENTRY.split('import ModeBoundaryLab')[0] + """
import Layout from '../../../docs/.vitepress/theme/Layout.vue'
import ReadingLibrary from '../../../docs/.vitepress/theme/components/ReadingLibrary.vue'
export default {extends:DefaultTheme, Layout, enhanceApp({app}){app.component('ReadingLibrary', ReadingLibrary)}}
"""


def run(work, cli, use_default):
    inputs = {path:digest(ROOT/path) for path in docs+components}
    for name in docs:
        target = work/name[5:]
        target.parent.mkdir(exist_ok=True, parents=True)
        body = (ROOT/name).read_text('utf8').replace('../../../.vitepress/theme/', '../../../../docs/.vitepress/theme/')
        target.write_text(body, 'utf8')
    (work/'public').mkdir()
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    folder = work/'.vitepress/theme'
    folder.mkdir(parents=True)
    settings = config.replace('scrollOffset:book.scrollOffset,', '') if use_default else config
    (folder.parent/'config.mjs').write_text(settings,'utf8')
    (folder/'index.js').write_text(entry,'utf8')
    proc = subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                          cwd=ROOT,capture_output=True,timeout=260)
    if proc.returncode:
        raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[-1200:])
    args = dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/')
    script = work/'visits.js'
    js = probe.read_text('utf8').replace("start+'papers/pixtral'", "start+'course/15-applications/traceable-index'")
    script.write_text(js.replace('__CONFIG__',json.dumps(args)), 'utf8')
    with http.serve(work,folder.parent/'dist'):
        visits = http.cli_run.exercise(str(cli),script)
    assert not visits['errors'] and len(visits['controls'])==2,visits
    for row in visits['controls']:
        assert row['namesExercise'] and row['removed'] and '只有 10 道题变了吗' in row['buttonTitle'], row
        assert row['heading']>110
        assert ('只有 10 道题变了吗' in row['atLink']) == (not use_default), row
        assert (row['heading']>128) == use_default, row
    assert inputs == {path:digest(ROOT/path) for path in docs+components}
    return dict(inputs=inputs, defaultOffset=use_default, script=digest(SELF), probe=digest(probe), actual=digest(script), result=visits)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    for version in sys.argv[2:]:
        assert version in ('default','revised')
        with TemporaryDirectory(prefix='topic-library-',dir=ROOT) as folder:
            where = Path(folder).resolve()
            receipt = run(where,Path(sys.argv[1]).resolve(strict=True),version=='default')
        assert not where.exists()
        target = SELF.with_name(SELF.stem+'-'+version+'.json')
        if not target.exists():
            write(target,dict(receipt,released=True,fixture=True,uploaded=False))
        print(receipt['result'],flush=True)
