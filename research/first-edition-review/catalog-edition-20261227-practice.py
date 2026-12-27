"""Inventory author disclosures and check a real opening in every part on two input devices."""
from importlib import import_module
from pathlib import Path
import json
import sys
from part17_reader_zip import HERE, ROOT, digest, read, write

SELF = Path(__file__).resolve()
JS = SELF.with_suffix('.js')
OLD = import_module('exercise-entries')
DRIVER = import_module('catalog-edition-20261227-reader')
EXAMPLES = """text-and-next-token|参考解答|不能。要看具体分词器
python-install-environments|加了两个包，为什么重新导出的固定版本多了五个？|图片工具又带来
tables-vectors-matrices-tensors|查看答案|小陈的题目数
two-layer-representations|查看解答|单调递增
unicode-and-utf8|为什么记录字素簇数量时，还要写 Unicode 版本？|两个剪刀符号
sequence-models|展开解答|两段输入都查
from-documents-to-training|查看解答|完整序列为
data-provenance|查看解答|不应因为正文相同
architecture-budgets|源码打印“非嵌入参数”时，为什么还能数到输出头？|计数函数从总数里
choosing-adaptation|查看解答|会通过训练更新
learning-from-scores|展开解答|新的期望是
training-step-execution|展开详解|单条路线两次前向
request-lifecycle|深入一点：为什么还会看到inference_mode|PyTorch提供
designing-task-evaluation|查看解答|更新后的数值是对的
application-client|展开详解|前两次尝试处理的是
image-inputs|答案：先写轴的名字，再写数字|8号位于
formulating-research-questions|展开完整解答|当前证据只比较完整组合"""


def probes(catalog):
    checks = []
    for i, line in enumerate(EXAMPLES.splitlines(), 1):
        name, heading, phrase = line.split('|')
        slug, = [r['slug'] for r in catalog if r['kind']=='course' and r['slug'].endswith('/'+name)]
        assert slug.startswith(f'course/{i:02d}-')
        checks.append((slug,heading,phrase))
    assert len(checks)==17
    return checks


def audit(work,cli):
    site,record, _ = DRIVER.locate(work)
    reader,_ = DRIVER.build.locate(work)
    OLD.ROOT = reader
    OLD.CATALOG = reader/'docs/.vitepress/theme/data/catalog.json'
    catalog = read(OLD.CATALOG)
    probes_to_run = probes(catalog)
    inventory = OLD.audit(site/'pages')
    counts = {k:v['pages'] for k,v in inventory['categories'].items()}
    assert counts == {'course':180,'paper':152,'model':103,'lab':117}
    assert not inventory['literal_backticks'] and not inventory['without_panels']
    print(inventory['categories'],flush=True)
    http = DRIVER.saved.http
    options = dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/zh-cn/',folder=work.as_posix(),
                   probes=probes_to_run)
    source = work/'answer-visit.js'
    source.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(options)),'utf8')
    with http.serve(work,site/'pages'):
        report = http.cli_run.exercise(str(cli),source)
    assert not report['errors'],report['errors'][:3]
    assert len(report['visits'])==34 and len(report['pictures'])==6
    assert {(v['width'],v['slug']) for v in report['visits']} == {
        (w, slug) for w in (320,1280) for slug,_,_ in probes_to_run}
    assert all(v['visible'] and v['opened'] and v['closed'] and v['overflow']<=1 for v in report['visits'])
    for picture in report['pictures']:
        picture['sha256']=digest(work/picture['file'])
    write(work/'answer-controls.json',dict(driver=digest(SELF),browser=digest(JS),manifest=record['manifest'],
          baseline=digest(Path(OLD.__file__)),source=record['source'],catalog=digest(OLD.CATALOG),
          panels=inventory,report=report))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    DRIVER.build.repo.last.shell()
    audit(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))
