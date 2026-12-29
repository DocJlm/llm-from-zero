"""Verify the archived reviews on their own inputs in an isolated, temporary Git index."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import posixpath
import re
import subprocess
import sys
from part11_proof import HERE,ROOT,git,sha,read

SOURCE='54c6c37e983747670432fbc6798215b311fbd770'
REVIEWS=HERE.relative_to(ROOT).as_posix()
CHART='docs/public/labs/archive-checksums.txt'
SIZES='docs/.vitepress/zip-sizes.json'
CAT='docs/.vitepress/theme/data/catalog.json'


def run():
    def command(cwd,*args,env=None,data=None):
        return subprocess.check_output(['git',*args],cwd=cwd,input=data,env=env)
    names={CHART,SIZES,CAT,REVIEWS+'/part10_audit.py',REVIEWS+'/part09_audit.py'}
    names.update(REVIEWS+'/part10-'+name+'.json' for name in ('archives','bundle'))
    cases=[]
    for part in ('09','10','11'):
        for letter in ('abcde' if part!='11' else 'abcd'):
            base=REVIEWS+'/part'+part+letter+'-goals-20261229'
            site=json.loads(git(SOURCE,base+'-site.json'))
            lab=json.loads(git(SOURCE,base+'-labs.json'))
            assert site['released'] and not site['errors']
            names.update(site['inputs'])
            names.update(lab['pages'])
            names.update("docs/public/"+row[2] for row in site['links'])
            names.update(base+ext for ext in ('.md','-labs.py','-labs.json','-site.py','-site.json','-site.js','-check.py'))
            for path in re.findall(r'\]\(([^)]+)\)',git(SOURCE,base+'.md').decode()):
                if not path.startswith('https://'):
                    names.add(posixpath.normpath(posixpath.join(REVIEWS,path)))
            cases.append(base+'-check.py')
    names.update('research/reading/'+name+ext for name in ['diy-llm-scaling-counts-20261210','scaling-trace-20261210'] for ext in ['.py','.json'])
    names.add('labs/43-attention-positions/attention_positions.py')
    names.update(command(ROOT,'ls-tree','-r','--name-only',SOURCE,'--','tests').decode().splitlines())
    assert len(cases)==14 and sha(git(SOURCE,CHART))=='1f7fe16f19582068f08c07c9802389e566a90c4d86601117555653236a87f68c'
    assert all(not os.path.isabs(n) and '..' not in Path(n).parts for n in names)
    with TemporaryDirectory(prefix='archived-review-') as folder:
        tmp=Path(folder).resolve()
        command(tmp,'init','-q','--initial-branch=history')
        assert not command(tmp,'remote')
        env=dict(os.environ,PYTHONPATH=str(tmp/REVIEWS),PYTHONDONTWRITEBYTECODE='1',
                 GIT_ALTERNATE_OBJECT_DIRECTORIES=command(ROOT,'rev-parse','--path-format=absolute','--git-path','objects').decode().strip())
        command(tmp,'update-ref','HEAD',SOURCE,env=env)
        command(tmp,'read-tree',SOURCE,env=env)
        command(tmp,'checkout-index','--stdin','-z',data=('\0'.join(sorted(names))+'\0').encode(),env=env)
        assert command(tmp,'write-tree',env=env)==command(ROOT,'rev-parse',SOURCE+'^{tree}')
        for script in cases:
            p=subprocess.run([sys.executable,'-B','-X','utf8',script],cwd=tmp,env=env,capture_output=True,encoding='utf8')
            if p.returncode:raise RuntimeError(script+'\n'+p.stderr[-680:])
            print(Path(script).name,p.stdout.strip()[:125],flush=True)
    assert not tmp.exists()
    print('historical checks',len(cases),'inputs',len(names),'released',flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run()
