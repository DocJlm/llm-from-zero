"""Download the three modified packages using the actual links of the staged pages."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json,sys
from part17_reader_zip import digest,read,write

browser=import_module('reader-seventeen-20261230-browser')
http,site=browser.http,browser.site
SELF=Path(__file__).resolve()
SCRIPT=SELF.with_suffix('.js')
PAGES=['zh-cn/labs/deepseek-mechanisms','zh-cn/course/11-reinforcement/learning-from-scores',
       'zh-cn/course/12-training-systems/training-step-execution']

def run(work,cli):
    repo,mark,stage=site.locate(work,True)
    manifest=read(stage/'manifest.json')
    rows=read(work/'update.json')['downloads']
    items=[]
    for path,slug in zip(sorted(rows),PAGES,strict=True):
        entry=rows[path]
        release=next((r for r in manifest['release'] if r['path']==path),None)
        name=Path(path).name
        item=dict(name=name,path=path,slug=slug,
                  label='下载 {download} 字节，解压后 {files} 个文件合计 {unpacked} 字节'.format(**entry))
        if release:
            file=stage/'release'/release['name']
            assert file.name==name and digest(file)==entry['sha256']
            assert release['url']=='https://github.com/DocJlm/llm-from-zero/releases/download/'+site.driver.prev.PREVIEW+'/'+name
            item.update(file=file.as_posix(),url=release['url'])
        else:
            assert digest(stage/'pages'/path)==entry['sha256']
        items.append(item)
    root=work/'output/playwright'
    root.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=root,prefix='packages-') as folder:
        out=Path(folder)
        with patch.object(http,'PORT',http.PORT+9),http.serve(out,stage/'pages'):
            cfg=dict(items=items,base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=out.as_posix())
            script=out/'links.js'
            script.write_text(SCRIPT.read_text('utf8').replace('__CONFIG__',json.dumps(cfg,ensure_ascii=False)),encoding='utf8')
            report=http.cli_run.exercise(str(cli),script)
        assert not report['errors']
        assert report['events']==[[w,v['path'],v['slug'],'url' in v,v['label']] for w in (320,1280) for v in items]
        files={}
        for width,path,*_ in report['events']:
            f=out/(str(width)+'-'+Path(path).name)
            assert f.resolve(strict=True).parent==out and f.is_file() and f.stat().st_size==rows[path]['download']
            assert digest(f)==rows[path]['sha256']
            files[f.name]=digest(f)
        assert len(files)==6
    assert not Path(folder).exists()
    write(work/'download-check.json',dict(driver=digest(SELF),script=digest(SCRIPT),source=mark['source'],
          manifest=mark['manifest'],events=report['events'],received=files,released=True,uploaded=False))
    print('six downloads matched staged bytes, local release fixture only')

if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run(site.driver.directory(sys.argv[1]),Path(sys.argv[2]).resolve(strict=True))
