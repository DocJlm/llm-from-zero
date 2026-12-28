"""Join old path misses to actual reading receipts, without treating a match as acceptance."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
BASE='8c338fe4a45e65bb25ebebfa406c66bdd781e636'
END='d8f3ee9db6accf309bd1b4663452443366218a84'
RECHECKS=('infilling-ties-20261227','stream-endpoints-20261227','tail-coverage-20261228',
          'cispo-groups-20261228','latent-rank-20261228','vision-downloads-20261228',
          'vision-denominators-20261228','ocr-pairing-20261228','history-branches-20261228')


def receipt(name):
    return json.loads((HERE/(name+'.json')).read_bytes())


def page_sha(commit,name):
    return sha256(subprocess.check_output(['git','--no-replace-objects','show',commit+':'+name],cwd=HERE)).hexdigest()


def audit():
    old=receipt('page-notes-20261227')
    new=receipt('visual-scoring-site-20261228-final')
    earlier=receipt('endpoints-site-20261228')
    assert old['author']==BASE and new['build']['source']==END
    selected={slug:row[1] for slug,row in old['pages'].items()
              if slug.startswith(('papers/','labs/')) and row[0]=='none'}
    seen={}
    for stem in RECHECKS:
        r=receipt(stem)
        for path,original in r.get('pages',r.get('inputs',{})).items():
            if not path.startswith(('docs/zh-cn/labs/','docs/zh-cn/papers/')):continue
            key=path.removeprefix('docs/zh-cn/').removesuffix('.md')
            assert key not in seen and selected[key]==original==page_sha(BASE,path)
            actual=page_sha(END,path)
            version='same'
            if actual!=original:
                if key=='labs/stock-infilling':
                    assert earlier['page']['renders'][path]['source']==actual
                    version='endpoints-site-20261228'
                else:
                    assert new['page']['files'][key]['source']==actual
                    version='visual-scoring-site-20261228-final'
            seen[key]=(stem,version)
    assert sum(v[1]=='same' for v in seen.values())==11
    for kind,count,hits in [('papers/',62,12),('labs/',24,8)]:
        group={path for path in selected if path.startswith(kind)}
        assert len(group)==count and len(group&set(seen))==hits
        print(kind,count,hits,count-hits)
    return seen, sorted(set(selected)-set(seen))


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if sys.argv[1:] not in [[],['--remaining']]:raise ValueError('expected --remaining or no arguments')
    checked,rest=audit()
    if sys.argv[1:]:
        for key in rest:print(key)
    else:
        for key,(review,latest) in sorted(checked.items()):print(key,review,latest)
