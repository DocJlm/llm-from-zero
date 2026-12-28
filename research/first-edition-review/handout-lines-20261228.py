"""Inspect the candidate hand calculation styles without changing the build under review."""
import json,sys
from importlib import import_module
from pathlib import Path
from hashlib import sha256
from part17_reader_zip import HERE,ROOT,digest,write

site=import_module('reward-site-20261228')
SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
changes="""/* Keep the three hand calculations readable when text is enlarged. */
.vp-doc :is(#two-pools, #outside-mass, #coverage-count) { text-wrap: balance; word-break: keep-all; overflow-wrap: anywhere; }
.vp-doc :is(#two-pools, #outside-mass, #coverage-count) ~ table:first-of-type :is(th, td) {
  min-width: 0;
  padding: .55em .42em;
  font-variant-numeric: tabular-nums;
}
.vp-doc :is(#two-pools, #outside-mass) ~ table:first-of-type {
  display: table;
  width: 100%;
}
.vp-doc #coverage-count ~ table:first-of-type :is(th, td) { white-space: nowrap; }
.vp-doc #coverage-count ~ table:first-of-type :is(th, td):first-child {
  position: sticky;
  left: 0;
  background: var(--vp-c-bg);
  box-shadow: 1px 0 var(--vp-c-divider);
}
@media (max-width: 480px) {
  .vp-doc :is(#two-pools, #outside-mass) ~ table:first-of-type :is(th, td) { padding-inline: .18em; }
  .vp-doc :is(#two-pools, #outside-mass) ~ .katex-block .katex-display .katex-html {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    row-gap: .6em;
  }
  .vp-doc #outside-mass ~ table:first-of-type td { white-space: nowrap; }
  .vp-doc #two-pools ~ table:first-of-type th { text-wrap: balance; font-size: .94em; }
}"""
file='docs/.vitepress/theme/style.css'
needle='.vp-doc .zip-space {'


def trial(work,cli):
    record,stage=site.locate(work)
    style=(ROOT/file).read_bytes()
    assert style.count(needle.encode())==1
    updated=style.replace(needle.encode(),(changes+'\n'+needle).encode())
    http=site.v.http
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',changes=changes,terms=site.terms,folder=work.as_posix())
    script=work/'check-handout-table.js'
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with http.serve(work,stage/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    rows=result['checks']
    assert not result['errors'] and len(rows)==24
    for x in rows:
        a=x['after']
        if 'file'in x:
            x['picture']=digest(work/x['file'])
            if 'equation' in x:x['formulaHash']=digest(work/x['equation'])
            print(x['id'],x['width'],a,flush=True)
    write(work/'handout-rows.json',dict(manifest=record['manifest'],script=digest(JS),driver=digest(SELF),
            before=sha256(style).hexdigest(),after=sha256(updated).hexdigest(),rows=rows))
    for x in rows:
        a=x['after']
        assert a['spill']<=1 and not a['cellOverflow'] and all(len(line)>1 for line in a['lines']),x
        assert a['dx']<=1 and (x['id']=='coverage-count' or a['table'][1]<=a['table'][0]+1),x


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    trial(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
