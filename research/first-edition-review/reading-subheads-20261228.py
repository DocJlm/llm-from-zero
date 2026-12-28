"""Compare the real progress component on two unabridged lessons with an isolated control."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, digest, write

SELF = Path(__file__).resolve()
JS = SELF.with_suffix('.js')
PIN = '55d0c6f1ae901f9476d90a5fd16ead320b0ad22c'
THEME = ROOT/'docs/.vitepress/theme'
COMPONENT = THEME/'components/ReadingProgress.vue'
prior = import_module('chunk-order-20261228-site')
http = prior.http
CASES = [('retrieval-answer-evaluation', key, level) for key, level in
         [('page-hit',4),('paired-hits',4),('fresh-index',4),('average-precision',3)]]
CASES.append(('traceable-index','chunk-comparison',4))


def test(work, cli, version):
    theme = work/'.vitepress/theme'
    theme.mkdir(parents=True)
    (work/'public').mkdir()
    (work/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    for name in prior.paths[:2]:
        target = work/name[5:]
        target.parent.mkdir(exist_ok=True, parents=True)
        body = (ROOT/name).read_text('utf8').replace('../../../.vitepress/theme/', '../../../../docs/.vitepress/theme/')
        target.write_text(body, 'utf8')
    (theme.parent/'config.mjs').write_text(prior.ruler.CONFIG.replace('sidebar:false,outline:false',
        'sidebar:book.themeConfig.sidebar,outline:book.themeConfig.outline').replace('cleanUrls:true',
        'cleanUrls:true,router:{prefetchLinks:false}'), 'utf8')
    entry = prior.ruler.ENTRY.split('import ModeBoundaryLab')[0]
    entry += """import {h} from 'vue'
import ReadingProgress from './ReadingProgress.vue'
export default {extends:DefaultTheme,Layout:()=>h(DefaultTheme.Layout,{},{
  'layout-bottom':()=>h(ReadingProgress)
})}
"""
    (theme/'index.js').write_text(entry,'utf8')
    raw = subprocess.check_output(['git','show',PIN+':'+COMPONENT.relative_to(ROOT).as_posix()],cwd=ROOT)
    text = raw.decode()
    original = '.vp-doc h2, .vp-doc h3'
    assert text.count(original) == 1
    if version == 'candidate':
        text = text.replace(original, original + ', .vp-doc h4')
    if version == 'current':
        text = COMPONENT.read_text('utf8')
    (theme/'ReadingProgress.vue').write_text(text.replace('../utils/', '../../../docs/.vitepress/theme/utils/'), 'utf8')
    proc = subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                          cwd=ROOT,capture_output=True,timeout=260)
    if proc.returncode:
        raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[-1400:])
    params = dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/', cases=CASES)
    script = work/'measure.js'
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(params)), 'utf8')
    with http.serve(work,work/'.vitepress/dist'):
        result = http.cli_run.exercise(str(cli),script)
    assert not result['errors'] and len(result['visits'])==10, result['errors']
    counts = {k:sum(row[k] for row in result['visits']) for k in ['actual','button','back']}
    print(version,counts,flush=True)
    return dict(mode=version, counts=counts, inputs={name:digest(ROOT/name) for name in prior.paths[:2]},
                rendered=digest(theme/'ReadingProgress.vue'), result=result)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    cli = Path(sys.argv[1]).resolve(strict=True)
    for mode in sys.argv[2:]:
        assert mode in {'original','candidate','current'}
        with TemporaryDirectory(prefix='subhead-preview-',dir=ROOT) as folder:
            record = test(Path(folder),cli,mode)
        assert not Path(folder).exists()
        output = SELF.with_name(SELF.stem+'-'+mode+'.json')
        data = dict(**record, script=digest(SELF), probe=digest(JS), original=PIN,
                    released=True, fixture=True, uploaded=False)
        if not output.exists():
            write(output,data)
        else:
            assert json.loads(output.read_bytes())==data
