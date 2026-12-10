"""Run the reader listing, compare with table cells, and check Lab91 primitives separately."""
import ast
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/"labs/91-grounded-answers"
DOC = ROOT/"docs/zh-cn/course/15-applications/retrieval-grounded-answers.md"


def listing(kind):
    section = DOC.read_text("utf8").split("{#join-replay}",1)[1].split("\n## 5",1)[0]
    mark = chr(96)*3
    return section.split(mark+kind+"\n",1)[1].split(mark,1)[0]


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def table():
    doc = DOC.read_text("utf8")
    intro = doc.split("{#join-evidence}",1)[1].split("{#join-replay}",1)[0]
    question, = re.findall('“(任务 L17[^”]+？)”',intro)
    rows = re.findall(r'^\| (E\d+) \| ([^|]+) \|$',intro,re.M)
    assert [key for key,t in rows]==['E01','E02','E03']
    records = dict(rows)
    assignment, = [node for node in ast.parse(listing('python')).body
                    if isinstance(node,ast.Assign) and node.targets[0].id=='records']
    assert ast.literal_eval(assignment.value)==records
    return question,records


def run():
    question,records = table()
    start,other,end = records.values()
    times = [datetime.fromisoformat(t.split()[-1]) for t in (start,other,end)]
    utc = [t.astimezone(timezone.utc) for t in times]
    assert [t.strftime('%Y-%m-%d %H:%M') for t in utc]==[
        '2025-03-15 15:58','2025-03-15 16:11','2025-03-15 16:06']
    def minutes(a,b):
        return (b-a).total_seconds()/60
    assert minutes(utc[0],utc[2])==8 and minutes(utc[0],utc[1])==13
    assert minutes(times[0].replace(tzinfo=None),times[2].replace(tzinfo=None))==68
    probes = [
        (start,end,'8 分钟'), (start,other,'任务或尝试不同'),
        (start,end.replace('L17','L18'),'任务或尝试不同'),
        (start,end.replace('结束','开始'),'动作不配对'),
        (end,start,'动作不配对'), (start[:-6],end,'缺少时间偏移'),
        (start,end[:-6],'缺少时间偏移'),
        (start,end.replace('01:06','00:57'),'结束早于开始'),
        (start,end.replace('01:06','00:58'),'0 分钟'),
        (start,'L17 a 结束 2025-03-15T16:06+00:00','8 分钟'),
        (start,end.replace('03-16','03-17'),'1448 分钟')]
    with TemporaryDirectory(prefix='联合引证 ') as name:
        tmp = Path(name)
        command = [sys.executable,'-I','-B','-X','utf8','check_interval.py']
        file = tmp/'check_interval.py'
        file.write_bytes(listing('python').encode())
        original = digest(file)
        output = subprocess.check_output(command,cwd=tmp).decode().splitlines()
        assert output==listing('text').splitlines()
        with file.open('a',encoding='utf8') as f:
            f.write('\nfor a,b,want in '+repr(probes)+':\n    print(compare(a,b))\n')
        all_lines = subprocess.check_output(command,cwd=tmp).decode().splitlines()
        assert all_lines==output+[r[2] for r in probes]
    return dict(python=platform.python_version(),document=digest(DOC),runner=digest(Path(__file__)),
                question=question,records=records,utc=[v.isoformat() for v in utc],code=original,
                output=output,probes=probes,scope='逐字执行正文脚本，另在临时副本追加十一组调用。8、13、68 为教学数据的计算结果，没有模型运行。')


def locate():
    sys.path.insert(0,str(LAB))
    import answers
    engine = answers.Engine()
    question,records = table()
    # Keep the three authored strings separate from the original Lab91 corpus and sealed requests.
    payload = dict(question=question,records=records)
    path = HERE/'joint-evidence-input.json'
    assert json.loads(path.read_bytes())==payload
    binding = answers.binding(path)
    rows,spans = [],[]
    for key,t in records.items():
        part = dict(kind="authored_text",text=t,**answers.text_range(t,0,len(t)))
        row = dict(id=key,record_id='joint-'+key,source_revision=binding['sha256'],text=t,
                   text_sha256=answers.sha(t.encode()),parts=engine._parts(t,[part],binding,'/records/'+key))
        rows.append(row)
        span = engine.locate(row,t,1)
        assert span['matches_found']==1 and span['support_status']=='not_reviewed'
        assert span['parts'][0]['file']==binding and span['parts'][0]['json_pointer']=='/records/'+key
        assert span['codepoints']==[0,len(t)] and span['utf8_text_bytes']==[0,len(t.encode())]
        spans.append(span)
    encoded = engine.encode(question,rows)
    assert encoded['direct_template_ids_equal'] and not engine.issued
    assert json.loads(encoded['messages'][1]['content'])['evidence']==[
        {k:r[k] for k in engine.template['evidence_fields']} for r in rows]
    try:
        engine.locate(rows[2],records['E02'],1)
    except answers.Rejected as err:
        assert err.code=='citation_rejected'
    else:
        raise AssertionError('wrong row accepted')
    assert not engine.issued
    return dict(document=digest(DOC),runner=digest(Path(__file__)),input=binding,runtime=engine.runtime,
                contract=engine.contract_id,tokenizer=engine.config['model'],model_files=engine.config['model_files'],
                tokens=encoded['input_tokens'],rendered_sha256=encoded['rendered_sha256'],
                token_ids_sha256=answers.identity(encoded['input_ids']),direct_ids_match=True,
                matches=spans,wrong_row='citation_rejected',issued_packets=len(engine.issued),
                scope='另取三条作者构造的教学文本，调用 Lab91 的字段分段、原文定位与聊天模板编码。未改冻结输入，未调用 prepare 或 check 签发或核验新包。未生成、自动审核支持关系或计入原测试矩阵。')


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['--locate']:
        result = locate()
        suffix = 'locate'
        print(result['tokens'],[s['codepoints'] for s in result['matches']])
    else:
        assert len(sys.argv)==1
        result = run()
        suffix = 'data-'+result['python']
        print(result['output'],len(result['probes']))
    path = HERE/('joint-evidence-'+suffix+'.json')
    path.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
