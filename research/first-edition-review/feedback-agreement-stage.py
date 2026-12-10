"""Rehearse the reviewed preference lesson in the local Pages tree."""
from importlib import import_module
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import HERE, ROOT, digest, read, write

STEM = 'feedback-agreement'
stage = import_module('joint-evidence-stage')
stage.STEM = STEM
stage.RECEIPT = HERE / (STEM + '-stage.json')
review = import_module('joint-evidence-rehearsal')
assert review.stem == STEM


def exercise(cli, receipt):
    lesson = import_module(STEM)
    lesson.BASE = 'http://127.0.0.1:4268/llm-from-zero/zh-cn'
    lesson.OUT = ROOT/'output/playwright'/(STEM+'-staged')
    lesson.OUT.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as temp:
        rows = [lesson.check(cli,Path(temp),width,theme) for width,theme in
                [(320,'dark'),(390,'light'),(1280,'light')]]
    normal = read(HERE/(STEM+'.json'))
    for new, old in zip(rows,normal['runs'],strict=True):
        assert new['href'] == old['href'].replace(':4267/',':4268/')
        for key in ('query','cells','urls','width','theme','errors','outside'):
            assert new[key] == old[key], key
    return dict(commit=receipt['commit'],manifest=receipt['manifest_sha256'],runs=rows,
                script=digest(lesson.SCRIPT),driver=digest(Path(lesson.__file__)))


def main():
    assert __debug__
    if len(sys.argv)==1:
        stage.build()
        return
    assert len(sys.argv)==4
    cli,folder,mode = sys.argv[1:]
    work = Path(folder).resolve(strict=True)
    receipt = stage.verify(work)
    if mode=='files':
        result = review.files(work,receipt)
    elif mode=='ui':
        result = review.probes.browser(receipt)
    elif mode=='exercise':
        result = exercise(cli,receipt)
    else:
        assert mode=='summary'
        result = review.summary(work,receipt)
        probe = HERE/(STEM+'-exercise.json')
        saved = read(probe)
        assert saved['commit']==receipt['commit'] and saved['manifest']==receipt['manifest_sha256']
        assert saved['script']==digest(HERE/(STEM+'.js')) and saved['driver']==digest(HERE/(STEM+'.py'))
        result['exercise_viewports'] = [run['width'] for run in saved['runs']]
        assert result['exercise_viewports']==[320,390,1280]
        for path in (Path(__file__),probe,HERE/(STEM+'.js'),HERE/(STEM+'.py')):
            result['evidence'][path.relative_to(ROOT).as_posix()]=digest(path)
        for run in saved['runs']:
            for name, expected in run['screenshot'].items():
                assert digest(ROOT/name)==expected
                result['evidence'][name]=expected
    write(HERE/(STEM+'-'+mode+'.json'),result)
    print(mode,result.get('queries'),result.get('documents'),result.get('changed_top16'))


if __name__=='__main__':
    main()
