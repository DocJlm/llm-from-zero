"""Use the compiled scoped component CSS temporarily on the isolated browser page."""
from importlib import import_module
import json
from pathlib import Path
from hashlib import sha256
import subprocess
import sys
from part17_reader_zip import ROOT, HERE, read, write, digest

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
reader=import_module('reader-pairs-20261228-reader')
http=reader.http
EXTRA=""".pairing :is(select,button,input[type="range"]) { min-height:44px; }
.group > div,.answer { text-wrap:balance; }
.answer strong { white-space:nowrap; }"""
VUE='docs/.vitepress/theme/components/PhiPairing.vue'


def main(work,cli):
    record,site=reader.locate(work)
    root,_=reader.project.locate(work)
    code=(root/VUE).read_text('utf8')
    assert code.count('</style>')==1 and EXTRA not in code
    after=code.replace('</style>',EXTRA+'\n</style>')
    compiler="""import {parse,compileStyle} from 'vue/compiler-sfc'
import {readFileSync} from 'node:fs'
const source=readFileSync(0,'utf8')
const {descriptor,errors}=parse(source)
if(errors.length) throw errors
const style=descriptor.styles[0]
const result=compileStyle({source:style.content,scoped:style.scoped,id:'data-v-sample',filename:'PhiPairing.vue'})
if(result.errors.length)throw result.errors
process.stdout.write(result.code)
"""
    css=subprocess.check_output(['node','--input-type=module','-e',compiler],cwd=root,input=after.encode()).decode()
    assert 'data-v-sample' in css
    args=dict(folder=work.as_posix(),base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',css=css)
    script=work/'control-size.js'
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(args)),'utf8')
    with http.serve(work,site/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    assert not result['errors'] and len(result['hits'])==12 and len(result['checks'])==8
    result.update(images={n:digest(work/n) for n in result['images']},program=digest(SELF),script=digest(JS),
                  source=record['source'],manifest=record['manifest'],original=digest(root/VUE),
                  proposed=sha256(after.encode()).hexdigest(),overlay=True)
    write(work/'controls-fit.json',result)
    print(result['before'],result['checks'][0],result['hits'][:4])


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    main(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
