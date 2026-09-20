"""Create original fixed teaching fixtures, before any formal pipeline run."""
from pathlib import Path
import hashlib
import json
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / 'labs/34-data-pipeline'


def write_json(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def main():
    (HERE/'data/raw').mkdir(parents=True, exist_ok=False)
    texts = {
        'r01': '首页 | 登录 | 帮助\r\n文件路径用来定位文件。相对路径从当前目录出发，绝对路径给出完整位置。\r\n',
        'r02': '首页 | 登录 | 帮助\r\n文件路径用来定位文件。相对路径从当前目录出发，绝对路径给出完整位置。\r\n',
        'r03': '同一个 café 可以有不同的码点写法。先保存原始字节，再决定是否进行规范化。',
        'r04': unicodedata.normalize('NFD', '同一个 café 可以有不同的码点写法。先保存原始字节，再决定是否进行规范化。'),
        'r05': '梯度下降先计算损失对参数的导数，再沿导数的反方向调整参数，步长由学习率控制。',
        'r06': '把误差往下降的方向推一点，就是一次参数更新；导数指出朝向，而每次走多远取决于学习率。',
        'r07': '本次练习使用同一份训练记录、同一初始参数和相同更新次数，其他设置全部固定。学习率设置为0.1。',
        'r08': '本次练习使用同一份训练记录、同一初始参数和相同更新次数，其他设置全部固定。学习率设置为0.01。',
        'r09': '文件路径用来定位文件。相对路径从当前目录出发，绝对路径给出完整位置。请记住这个区别。',
        'r10': 'x = 1\nprint(x)\n',
        'r11': '首页 | 登录 | 帮助\n点击订阅\n',
        'r12': ' \n\t\n',
        'r13': b'broken UTF-8: \xff\xfe\x80',
        'r14': '这段学习记录的来源说明尚未补齐。即使文字看起来通顺，也不能把缺失的依据改成已核验。',
        'r15': '课程自测原题：数组形状是二行三列，全部元素相加后得到几个数？参考答案：一个数。',
        'r16': '有一张两行、每行三个元素的表，把六个数合起来求总和，结果是一个标量。这就是那道自测题的答案。',
        'r17': '记录甲：训练数据提供更新参数的目标。一次更新可以汇总多条记录的梯度。',
        'r18': '记录乙：验证数据用来比较候选设置。观察过很多次后，它也会影响我们的选择。',
        'r19': '这份代码笔记解释 cookie 这个变量名。不能因为正文出现某个网页词语，就删除整篇程序说明。',
        'r20': '原始记录写作Ａ=１，另一份写作A=1。全角与半角是否合并，必须由任务决定，不能只靠看起来相似。',
        'r21': '立即领取学习优惠立即领取学习优惠立即领取学习优惠立即领取学习优惠立即领取学习优惠。',
        'r22': '列表中的索引从零开始。取第一个元素时写下标零，访问不存在的下标会触发错误。',
    }
    records = []
    for rid, content in texts.items():
        raw = content if isinstance(content, bytes) else content.encode('utf-8')
        path = HERE/'data/raw'/f'{rid}.bin'
        path.write_bytes(raw)
        records.append({
            'id': rid, 'source_group': 'notebook-A' if rid in {'r17','r18'} else f'source-{rid}',
            'raw_path': f'raw/{rid}.bin', 'raw_sha256': hashlib.sha256(raw).hexdigest(),
            'origin': 'original synthetic teaching fixture, not a fetched webpage',
            'author': '零基础入门大模型项目', 'source_version': 'lab34-v1-20260920',
            'locator': f'lab34://original/{rid}', 'acquired_at': '2026-09-20',
            'artifact_license': 'project LICENSE.md applies to this original fixture',
            'scenario_review': {'status': 'unknown' if rid=='r14' else 'allowed_for_exercise',
                                'basis': 'synthetic missing evidence' if rid=='r14' else 'original exercise provenance known'},
        })
    with (HERE/'data/records.jsonl').open('x', encoding='utf-8', newline='\n') as stream:
        for row in records: stream.write(json.dumps(row, ensure_ascii=False)+'\n')
    config={'version':'lab34-pipeline-v1', 'normalization':'NFC',
            'drop_exact_lines':['首页 | 登录 | 帮助','点击订阅'], 'min_nonspace_chars':20,
            'ngram':3, 'near_numerator':85, 'near_denominator':100,
            'contamination_ngram':8, 'split_salt':'lab34-fixed-v1',
            'split_buckets':{'train':7,'validation':2,'test':1}}
    write_json(HERE/'config.json',config)
    references=[{'id':'eval-array-sum','text':'数组形状是二行三列，全部元素相加后得到几个数？','origin':'original synthetic evaluation question'}]
    with (HERE/'data/evaluation-reference.jsonl').open('x',encoding='utf-8',newline='\n') as stream:
        for row in references:stream.write(json.dumps(row,ensure_ascii=False)+'\n')
    oracle={
        'created_before_formal_run':True,
        'scope':'manual fixture intent; not input to production pipeline; all labels visible development material',
        'duplicate_families':[['r01','r02','r09'],['r03','r04'],['r05','r06']],
        'must_keep_distinct_pairs':[['r07','r08']],
        'content_to_keep':['r01','r03','r05','r07','r08','r10','r17','r18','r19','r20','r22'],
        'content_to_reject':['r11','r12','r13','r14','r15','r16','r21'],
        'contaminated':['r15','r16'],
        'reasons':{
            'r01/r02/r09':'same path lesson; navigation/copy/small appended reminder do not add intended learning content',
            'r03/r04':'canonical Unicode variants of identical content',
            'r05/r06':'intentional paraphrase of the same gradient update lesson',
            'r07/r08':'different learning rates are meaningful experimental settings; do not merge',
            'r10':'short but valid executable Python; minimum length can wrongly drop it',
            'r11/r12':'navigation only or blank', 'r13':'undecodable byte fixture',
            'r14':'synthetic provenance review unresolved',
            'r15/r16':'planted question/answer and paraphrase of evaluation reference',
            'r21':'repetitive promotional filler; length alone will not detect it',
        }}
    write_json(HERE/'data/oracle.json',oracle)
    paths=[HERE/'config.json',*sorted((HERE/'data').rglob('*'))]
    pre={p.relative_to(HERE).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file()}
    write_json(HERE/'predeclared-inputs.json', {'date':'2026-09-20','saved_before_formal_run':True,'sha256':pre})
    print(f'Created {len(records)} original raw records; no pipeline run or model training')


if __name__=='__main__':main()
