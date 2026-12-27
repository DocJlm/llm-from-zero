"""Rebuild selectable labels in our 21 authored plots using the original plot coordinates.

Uses only the Python standard library. No font, data set, model or plotting package is loaded.
Read the input from the pinned author revision. With no flags, compare only.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
import re
import subprocess
import xml.etree.ElementTree as ET


SELF = Path(__file__).resolve()
ROOT = SELF.parents[2]
PIN = '432cc769e9380d1bb732c2593c88d6f1928f98c0'
WEB = 'docs/public/'
LAB = 'labs/133-index-pool/'
FOLDER = WEB + LAB
GATE = 'figures/gate-results.svg'
PACKAGE = LAB + 'indexpool-v1.zip'
SVG = 'http://www.w3.org/2000/svg'
NS = {'': SVG, 'xlink': 'http://www.w3.org/1999/xlink', 'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#',
      'dc': 'http://purl.org/dc/elements/1.1/', 'cc': 'http://creativecommons.org/ns#'}
for prefix, value in NS.items():
    ET.register_namespace(prefix, value)
FONT = "system-ui, 'Microsoft YaHei', 'PingFang SC', 'Noto Sans CJK SC', sans-serif"


def sha(data):
    return sha256(data).hexdigest()


def before(path):
    return subprocess.check_output(['git', 'show', PIN + ':' + path], cwd=ROOT)


def parse(raw):
    return ET.fromstring(raw, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))


def tag(e):
    return e.tag.split('}')[-1] if isinstance(e.tag, str) else '#'


def svg(name):
    return '{' + SVG + '}' + name


def groups(root):
    return [n for n in root.iter(svg('g')) if re.fullmatch('text_[0-9]+', n.get('id', ''))]


def geometry(root):
    # Keep every mark, coordinate, clip, style and layer outside the lettering.
    def visit(el):
        if tag(el) in ('title', 'desc', 'metadata', '#'):
            return None
        if tag(el) == 'g' and el.get('id', '').startswith('text_'):
            return ('label', el.get('id'))
        return (el.tag, sorted(el.attrib.items()), (el.text or '').strip(),
                [v for child in el if (v := visit(child)) is not None])
    return sha(json.dumps([visit(el) for el in root if tag(el) not in ('title', 'desc', 'metadata')]).encode())


NOTES = {
    'fixed-compute-v2': ('同一笔预算，要在参数和数据之间分配',
        '在预设函数中，参数量乘以训练词元数固定为 10 的 16 次方。分给 5000 万个参数和 2 亿个训练词元时，函数取最小值，约为 2.13137。'),
    'preference-loss': ('改变偏好目标，最低点也会改变',
        '横轴是 A 与 B 的分数差。软目标为 0.6 和 0.99 时，交叉熵分别在约 0.405 和 4.595 处最低。硬目标 1 没有有限的最低点。'),
    'routing-example': ('选谁和分给它多少权重',
        '按修正分数选中专家 2 和 1。再用原始分数 0.55 和 0.65 分配总权重 2.5，得到约 1.145833 和 1.354167。'),
    'pythia-checkpoints': ('Pythia 三个检查点的平均负对数概率',
        '依次看第 0、3000、143000 步。三句英文的均值为 10.892、5.432、5.156，三句中文为 10.962、4.060、3.632。两组预测位置数分别为 39 和 66。'),
    'aggregation-v2': ('同一份记录，可以算出四个不同指标',
        '四题每题做三次。平均单次部分分约 0.333，每题最高部分分的均值为 0.625。单次完整成功比例约 0.167，至少成功一次的任务占一半。'),
    'routing-v2': ('验证例上选出的阈值，在测试例上还管用吗？',
        '按贪心、共识、阈值 0.75 路由的顺序，八道验证例分别答对 5、4、7 道。冻结阈值后，四道测试例分别答对 2、1、2 道。这是构造例子。'),
    'v2-sink': ('零值槽分走了多少注意力？',
        '两个真实位置的分数都为零。零值槽分数从负 2 变为 0 再变为 2，每个真实位置的权重从约 0.468 变为 0.333 再变为 0.107。'),
    'batch-averages': ('最后一小批，不能当作另一半数据',
        '四条记录分成三条和一条两批。若给两批均值相同权重，前三条记录各占六分之一，最后一条独占一半。逐条等权时每条占四分之一。'),
    'checkpoint-divergence': ('权重已经恢复，下一步仍可能走偏',
        '第 3 步保存。完整恢复的最大参数绝对差一直为零。分别漏掉动量、调度器计数、随机状态或数据游标后，更新轨迹与连续训练分开。'),
    'initialization-signal': ('同样的六层，初始化幅度不同',
        '幅度取基准的 0.25、1 和 2 倍。经过六层后，平方均值依次约为 5.82 乘 10 的负 8 次方、0.977 和 4001.49。纵轴是对数刻度。'),
    'continued-pretraining-loss': ('继续训练时，新旧材料要一起检查',
        '两支都训练 60 步。上图看旧域学习笔记，下图看新域算式说明。只看新域时新域目标出现 1920 次，一半重放时出现 960 次。纵轴是平均负对数似然。'),
    'first-lm-loss': ('训练集越来越熟，验证集却开始变差',
        '每 20 步评估一次。第 60 步的验证损失 5.027 是这些观测点中的最低值。第 200 步训练损失降至 0.190，验证损失升至 5.651。'),
    'stability-updates': ('梯度裁剪后，参数仍可能迈出大步',
        '比较峰值学习率 0.003 和 0.3。两组裁剪阈值都为 1。纵轴是对数刻度，表示每步参数改变量的范数除以更新前参数的范数。'),
    'profiler-t4-intervals': ('一次更新中的五个直接子区间',
        'CPU 诊断记录的父区间为 4.598 毫秒。清梯度、前向、损失、反向和优化器区间分别为 0.086、1.169、0.185、1.961 和 1.129 毫秒。'),
    'recompute-segments': ('把十六层切成几段？',
        '在等大小链的假设下，段数为 1、2、4、8、16 时，两项合计依次为 17、10、8、10、17 个单位。四段时两项各占四个单位。'),
    'roofline-hypothetical': ('同一段工作，两条资源上界',
        '在假想带宽和计算量下，运算强度从每字节 2 次浮点运算提高到 20 次，速率上界从 0.2 提高到 2 TFLOP/s。空心点表示公式上界。'),
    'gate-results': ('学习门是否稳定优于均匀池？',
        '三个种子在四个验证点中都选中第 256 步。测试时均匀池找回率约 0.398，三个学习门约为 0.398、0.396、0.398。最后一列比较覆盖的教师概率质量。'),
}
NOTES['pythia-checkpoints-mobile'] = (NOTES['pythia-checkpoints'][0] + '（上下排列）', NOTES['pythia-checkpoints'][1])
for base in ['fixed-compute', 'aggregation', 'routing']:
    title, description = NOTES[base + '-v2']
    NOTES[base] = (title + '（初版布局）', description)

def runs(s):
    """Plain labels except for powers of ten. Keep superscripts as actual digits."""
    m = re.fullmatch(r'\$\\mathdefault\{10\^\{(-?\d+)\}\}\$', s)
    if m:
        return '10^{' + m[1] + '}'
    if '$' in s:
        s = s.replace(r'$C = 6\times10^{16}$', 'C = 6×10^{16}')
        s = s.replace(r'$L = 1 + 4 / \sqrt{N / 10^6} + 8 / \sqrt{D / 10^6}$',
                      'L = 1 + 4 / √(N / 10^{6}) + 8 / √(D / 10^{6})')
        s = s.replace('$ND = 10^{16}$', 'ND = 10^{16}')
    assert '$' not in s and '\\' not in s
    return s


def make_text(label, old, key):
    # In the vector backend, the origin is on the baseline, with 100 units per em.
    transform = old.attrib['transform']
    match = re.fullmatch(r'(translate\([^)]+\)(?: rotate\(-90\))?) scale\(([.\d]+) -\2\)', transform)
    assert match, transform
    pos, scale = match.groups()
    size = float(scale) * 100
    uses = old.findall(svg('use'))
    assert uses and set(map(tag, old)) <= {'defs', 'use', 'path'}
    assert '$' in label or len(label) == len(uses)
    # Match the old line's horizontal advance. Last-glyph advances are estimates,
    # with separate cases for the smaller exponent and full-width punctuation.
    x = uses[-1].get('transform', 'translate(0 0)').split('(')[1].split()[0]
    last = label[-1]
    tail = 42 if last == '$' else 100 if ord(last) > 127 else 59 if last.isdigit() else 55
    width = (float(x) + tail) * float(scale)
    # Fixed label-only corrections after inspecting both render sizes.
    # The first routing export placed its long ticks left of the viewBox.
    if key == 'routing' and label == '阈值 0.75 路由':
        assert pos.startswith('translate(-2.9425 ')
        pos = pos.replace('translate(-2.9425 ', 'translate(4 ')
        width -= 6.9425
    if key in ('initialization-signal', 'batch-averages') and size == 20:
        pos += ' translate(0 4)'
    if key == 'checkpoint-divergence' and label in ('相对连续训练的', '最大参数绝对差'):
        size, width = 10.2, width * 0.85
        pos += ' translate(6.3 0)'
    if key == 'gate-results' and label == '直接top8':
        pos += ' translate(0 4)'
    if key.startswith('fixed-compute') and label == '参数量 N（百万，对数坐标）':
        pos += ' translate(0 -3)'
    if label.startswith('$L = '):
        pos += ' translate(0 3)'
    attrs = dict(transform=pos, textLength=f'{width:.5f}', lengthAdjust='spacingAndGlyphs')
    attrs['font-size'] = f'{size:g}'
    attrs['font-family'] = FONT
    if 'style' in old.attrib:
        attrs['style'] = old.get('style')
    parts = re.split(r'\^\{(-?\d+)\}', runs(label))
    text = ET.Element(svg('text'), attrs)
    text.text = parts[0]
    for i in range(1, len(parts), 2):
        exp = ET.SubElement(text, svg('tspan'), {'font-size': '72%', 'baseline-shift': 'super'})
        exp.text = parts[i].replace('-', '−')
        exp.tail = parts[i+1]
    if len(parts) > 1:
        text.set('aria-label', re.sub(r'10\^\{(-?\d+)\}', lambda m: '10 的 ' +
                                      m[1].replace('-', '负 ') + ' 次方', runs(label)))
    return text


def render(raw, key):
    doc = parse(raw)
    shape = geometry(doc)
    title, desc = NOTES[key]
    assert tag(doc) == 'svg'
    for el in list(doc):
        if tag(el) == 'title':
            doc.remove(el)
    doc.set('role', 'img')
    doc.set('lang', 'zh-Hans')
    doc.set('aria-labelledby', 'chart-title')
    doc.set('aria-describedby', 'chart-description')
    for i, (name, identifier, text) in enumerate([('title', 'chart-title', title),
                                                  ('desc', 'chart-description', desc)]):
        e = ET.Element(svg(name), id=identifier)
        e.text = text
        doc.insert(i, e)
    lines = []
    for block in groups(doc):
        assert list(map(tag, block)) in [['#', 'g'], ['#', 'g', '#', 'g']]
        children = list(block)
        block[:] = []
        for annotation, layout in zip(children[::2], children[1::2], strict=True):
            s = annotation.text[1:-1]
            assert annotation.text == ' ' + s + ' '
            native = make_text(s, layout, key)
            block.append(native)
            lines.append(runs(s))
    assert lines and len(lines) == len(re.findall(b'<!-- ', raw))
    # Indenting mixed text and tspan children would introduce visible spaces.
    data = ET.tostring(doc, encoding='utf-8', xml_declaration=True)
    data = re.sub(br'[ \t]+(?=\n)', b'', data).rstrip() + b'\n'
    copy = parse(data)
    assert geometry(copy) == shape
    assert copy.get('viewBox') == doc.get('viewBox')
    assert len(list(copy.iter(svg('text')))) == len(lines)
    IDs = [e.get('id') for e in copy.iter() if 'id' in e.attrib]
    assert len(IDs) == len(set(IDs))
    for e in copy.iter():
        assert tag(e) not in {'image', 'script', 'foreignObject', 'font', 'glyph'}
        for k, v in e.items():
            if k.endswith('href'):
                assert v.startswith('#') and v[1:] in IDs
            assert not k.lower().startswith('on')
    assert not re.search(br'(?:MicrosoftYaHei|LastResortHE|STIXSizeOneSym|DejaVuSans)-', data)
    return data, dict(original=sha(raw), output=sha(data), geometry=shape, labels=len(lines),
                      before=len(raw), after=len(data), viewBox=doc.get('viewBox'))

def rebuild(bundle, chart, original):
    output = BytesIO()
    name, meta = 'lab133/' + GATE, 'lab133/MANIFEST.json'
    with ZipFile(BytesIO(bundle)) as old, ZipFile(output, 'w', ZIP_DEFLATED) as target:
        assert len(old.namelist()) == len(set(old.namelist())) == 28
        assert old.read(name) == original == before(LAB + GATE)
        manifest = json.loads(old.read(meta))
        assert manifest['manifest_excludes_itself'] and len(manifest['files']) == 27
        rec, = [v for v in manifest['files'] if v['member'] == name]
        assert rec['source_path'] == LAB + GATE
        assert rec['source_sha256'] == rec['member_sha256'] == sha(original)
        rec.update(source_sha256=sha(chart), member_sha256=sha(chart), bytes=len(chart))
        changes = {name: chart, meta: (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode()}
        for item in old.infolist():
            raw = old.read(item)
            target.writestr(item, changes.get(item.filename, raw), compresslevel=6)
    new = output.getvalue()
    with ZipFile(BytesIO(bundle)) as old, ZipFile(BytesIO(new)) as out:
        assert old.namelist() == out.namelist()
        assert {a for a in out.namelist() if old.read(a) != out.read(a)} == {name, meta}
        assert set(out.namelist()) == {r['member'] for r in manifest['files']} | {meta}
        for row in manifest['files']:
            data = out.read(row['member'])
            assert len(data) == row['bytes'] and sha(data) == row['member_sha256']
        assert sum(n.endswith('.pt') for n in out.namelist()) == 10
    return new


def once(body, old, new):
    assert body.count(old.encode()) == 1
    return body.replace(old.encode(), new.encode())


def plan():
    paths = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/WEB).rglob('*.svg') if p.name != 'favicon.svg')
    assert len(paths) == 21 and set(NOTES) == {Path(p).stem for p in paths}
    outputs, plots = {}, {}
    for p in paths:
        data, report = render(before(p), Path(p).stem)
        outputs[p] = data
        plots[p[len(WEB):]] = report
    assert sum(r['labels'] for r in plots.values()) == 536
    chart = FOLDER + 'gate-results.svg'
    outputs[LAB + GATE] = outputs[chart]
    prior = before(WEB + PACKAGE)
    assert sha(prior) == 'b82b0462c55eabcfa5b024ba2d2d599a20309051006e3cc6977e48f2274983cd'
    new = outputs[WEB + PACKAGE] = rebuild(prior, outputs[chart], before(chart))
    notes = FOLDER + 'source-notes-v1.txt'
    outputs[notes] = once(before(notes), '本包没有包含上游论文、模型权重或第三方依赖。',
                          '包内含本书实验生成的数据和小模型权重。没有附上游论文、GLM 权重或第三方依赖。')
    outputs[notes] += '\n图表修改说明\n网页和包内的 gate-results.svg 使用可选择的文字，保留原验证点、柱形与坐标。图片说明增加了三组验证选择和测试读数。PNG 和实验输出保持原样。\n'.encode()
    sums = FOLDER + 'SHA256SUMS.txt'
    content = before(sums)
    for path in [chart, WEB + PACKAGE, notes]:
        content = once(content, sha(before(path)), sha(outputs[path]))
    outputs[sums] = content
    for key in ['scripts/experiment-notices.py', 'scripts/pages-downloads.json']:
        raw = once(before(key), sha(prior), sha(new))
        if key.endswith('.json'):
            raw = once(raw, str(len(prior)), str(len(new)))
        outputs[key] = raw
    report = dict(source=PIN, plots=plots, labels=sum(v['labels'] for v in plots.values()),
                  originalBytes=sum(v['before'] for v in plots.values()), currentBytes=sum(v['after'] for v in plots.values()),
                  archive=dict(path=PACKAGE, previous=sha(prior), current=sha(new), bytes=len(new),
                               unchanged=26, members=28, tensors=10))
    return outputs, report


def main(write):
    files, result = plan()
    if write:
        for name, data in files.items():
            assert (ROOT/name).read_bytes() in (before(name), data), name
        for name, data in files.items():
            path = ROOT/name
            if path.read_bytes() != data:
                path.write_bytes(data)
    for name, data in files.items():
        assert (ROOT/name).read_bytes() == data, name
    for line in files[FOLDER + 'SHA256SUMS.txt'].decode().splitlines():
        expected, name = line.split('  ')
        assert sha((ROOT/FOLDER/name).read_bytes()) == expected
    result['driver'] = sha(SELF.read_bytes())
    receipt = SELF.with_suffix('.json')
    if write and not receipt.exists():
        receipt.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode())
    assert json.loads(receipt.read_bytes()) == result
    print(result['labels'], result['originalBytes'], result['currentBytes'], result['archive'])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    cli = ArgumentParser()
    cli.add_argument('--write', action='store_true')
    main(cli.parse_args().write)
