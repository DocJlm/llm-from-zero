"""Replay the second part's published examples in temporary learning directories."""
import codecs
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
DOCS = HERE.parents[1] / 'docs/zh-cn/course/02-computer-python'
sources = {}


def fences(slug):
    path = DOCS / (slug + '.md')
    sources[slug] = hashlib.sha256(path.read_bytes()).hexdigest()
    return re.findall(r'^`{3}[^\n]*\n(.*?)^`{3}', path.read_text('utf8'), re.M | re.S)


def listing(blocks, *markers):
    """Require one complete listing instead of inferring its position from adjacent examples."""
    matches = [code for code in blocks if all(marker in code for marker in markers)]
    if len(matches) != 1:
        raise ValueError(f'Expected one listing for {markers!r}, found {len(matches)}')
    return matches[0]


def practice_tools_source(blocks):
    """Find the reader's complete practice_tools.py in either revision of lesson 204."""
    matches = [code for code in blocks if code.startswith("def validate_record(record):")
               and "\ndef summarize(" in code]
    if len(matches) != 1:
        raise ValueError(f"Expected one practice_tools.py listing, found {len(matches)}")
    return matches[0]


def run(args, cwd, stdin=None, status=0):
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8',
               PIP_DISABLE_PIP_VERSION_CHECK='1', NO_COLOR='1', GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL=os.devnull)
    result = subprocess.run(args, cwd=cwd, input=stdin, capture_output=True, encoding='utf8',
                            errors='replace', timeout=150, env=env)
    assert result.returncode == status, (args, result.stdout[-900:], result.stderr[-900:])
    return result


def save(folder, name, content):
    dest = folder / name
    dest.write_text(content, encoding='utf8')
    return dest


def powershell(exe, folder, code):
    # EncodedCommand also preserves Chinese literals in Windows PowerShell 5.1.
    import base64
    script = "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)\n" + code
    payload = base64.b64encode(script.encode('utf-16-le')).decode()
    return run([exe, '-NoLogo', '-NoProfile', '-NonInteractive', '-EncodedCommand', payload], folder).stdout


def filesystem(tmp):
    blocks = fences('files-paths-terminal')
    expected = blocks[9].strip().splitlines()
    evidence = []
    for name in ['powershell','pwsh','bash']:
        root = tmp / ('路径 ' + name)
        root.mkdir()
        if name == 'bash':
            shell = os.environ.get('REVIEW_BASH') or shutil.which('bash')
            code = '\n'.join([blocks[6], blocks[8], blocks[11], 'rc=$?', 'test "$rc" -ne 0 || exit 20',
                              blocks[13], 'cd llm-study', blocks[15], blocks[17]])
            out = run([shell,'--noprofile','--norc','-c',code], root).stdout
        else:
            code = '\n'.join([blocks[4],blocks[7],blocks[10],
                              'if ($?) { throw "Expected a missing relative path" }', blocks[12],
                              'Set-Location llm-study',blocks[14],blocks[16]])
            out = powershell(name,root,code)
        study = root / 'llm-study'
        raw = (study/'notes.txt').read_bytes()
        assert raw.decode('utf-8-sig').splitlines() == expected
        assert all(out.count(line) >= 3 for line in expected)
        assert (study/'my notes').is_dir() and (study/'data').is_dir()
        evidence.append(dict(shell=name, bom=raw.startswith(codecs.BOM_UTF8), lines=expected,
                             reads=[out.count(line) for line in expected]))
    return evidence


def environment(study):
    b = fences('python-install-environments')
    run([sys.executable,'-m','venv','.venv'],study)
    exe = study/'.venv/Scripts/python.exe'
    assert powershell('pwsh',study,b[12]).splitlines() == [str(exe),'True']
    hello = save(study,'hello.py',b[14])
    assert powershell('pwsh',study,b[15]).strip() == b[17].strip()
    hello.write_text(b[14].replace('2 + 3','2 * 3'),encoding='utf8')
    assert powershell('pwsh',study,b[18]).splitlines() == [str(exe),'你好，学习助手。','6']
    # Check the installer independently of PowerShell's last-command exit status.
    run([exe,'-m','pip','install','cowsay==6.1'],study)
    save(study,'requirements.txt',b[23])
    run([exe,'-m','pip','install','-r','requirements.txt'],study)
    frozen = powershell('pwsh',study,b[26]).splitlines()
    assert 'cowsay==6.1' in frozen
    demo = save(study,'cow_demo.py',b[22])
    cow = run([exe,demo],study).stdout
    assert 'Hello, Python!' in cow and '^__^' in cow
    save(study,'read_notes.py',b[27])
    parent = listing(b, 'Set-Location ..', r'.\llm-study\read_notes.py')
    notes = powershell('pwsh',study,parent).strip()
    assert notes == (study/'notes.txt').read_text('utf-8-sig').strip()
    return dict(python=sys.version.split()[0], isolated=True, edited_hello=6, frozen=frozen,
                cow_message='Hello, Python!', parent_directory_read=notes)


def programming(study):
    b = fences('variables-branches-loops')
    d = fences('exceptions-and-debugging')
    exe = study/'.venv/Scripts/python.exe'
    def script(name, content, **args):
        return run([exe,save(study,name,content)],study,**args)

    summary = listing(b, 'valid_count = 0', 'total_questions = valid_count * question_count')
    printed = listing(b, '有效记录： 4 次', '总体答对比例： 0.6')
    single = listing(b, 'raw = input(', '记录成功')
    review = listing(b, 'print(review_count)')
    totals = []
    for values in ([8,10,6,0],[0,8,10],[11,-1,8],[],[11,-1],[10,11,0,8],[0]):
        out = script('practice_summary.py',summary.replace('[8, 10, 6, 0]',str(values))).stdout
        valid = [v for v in values if 0<=v<=10]
        assert f'有效记录： {len(valid)} 次' in out
        assert f'合计答对： {sum(valid)} 道' in out
        assert f'达标记录： {sum(v>=8 for v in valid)} 次' in out
        last = out.splitlines()[-1]
        expected = f'总体答对比例： {sum(valid)/(10*len(valid))}' if valid else '没有有效记录，暂不计算答对比例。'
        assert last == expected
        totals.append(dict(records=values,last=last))
        if values == [8,10,6,0]: assert out.strip() == printed.strip()
    for raw in ['8','0','10','11','八']:
        out = script('input_demo.py',single,stdin=raw+'\n').stdout
        assert ('记录成功' if raw in ['8','0','10'] else '超出范围' if raw=='11' else '没能读成整数') in out
    for content, expected in [(listing(b, 'print(correct, saved)'), '5 4'),
                              (listing(b, 'elif correct == 10:'), '达标'),
                              (listing(b, 'if correct == 10:', 'elif correct >= 8:'), '全对'),
                              (review, '2')]:
        assert script('loop.py',content).stdout.strip() == expected
    assert script('loop.py',review.replace('[8, 10, 6, 0]','[]')).stdout.strip() == '0'

    save(study,'practice_tools.py',practice_tools_source(fences('functions-and-dictionaries')))
    text = fences('text-files-and-json')
    save(study,'practice_io.py',text[9])
    data = study/'data'
    if not data.exists(): data.mkdir()
    save(data,'practice.json',text[6])
    errors = []
    for idx, kind in [(2,'SyntaxError'),(3,'TypeError'),(6,'TypeError')]:
        failure = script('broken.py',d[idx],status=1)
        last = failure.stderr.splitlines()[-1]
        assert last.startswith(kind+':')
        errors.append(last)
    fixed = script('fixed.py',d[3].replace('"8"', '8')).stdout.strip()
    assert fixed == "{'accuracy': 0.8}"
    for raw, expected in [('10','记录题数： 10'),('0','题数必须大于 0'),('三道','请输入整数')]:
        assert expected in script('read_input.py',d[8],stdin=raw+'\n').stdout
    assert '加载条数： 4' in script('explain_load.py',d[9]).stdout
    chain = script('explain_load.py',d[9].replace('"practice.json"','"missing.json"'),status=1).stderr
    assert 'FileNotFoundError:' in chain and 'direct cause' in chain and 'ValueError: 无法加载练习记录' in chain
    assert script('finally_demo.py',d[10]).stdout.splitlines() == ['开始检查','结束本次检查','没有生成报告： 演示用的坏记录']
    assert script('check_summary.py',d[11]).stdout.strip() == '四项检查通过'
    assert script('check_bool.py',d[16]).stdout.strip() == '通过：布尔值被拒绝'
    step = save(study,'step_summary.py',d[12])
    debugger = run([exe,'-m','pdb',step],study,stdin=d[15]).stdout
    values = re.findall(r'^\(Pdb\) (0(?:\.6)?)\s*$',debugger,re.M)
    assert values == ['0','0','0.6'] and 'Breakpoint 1' in debugger
    return dict(totals=totals,input_cases=['8','0','10','11','八'],exceptions=errors,
                corrected=fixed, chained=['FileNotFoundError','ValueError'],pdb=values)


def version_control(tmp,study):
    b = fences('git-and-reading-projects')
    project = tmp/'练习 Git'
    project.mkdir()
    def git(*args):
        return run(['git','-c','color.ui=false',*args],project).stdout
    def commands(i):
        return [git(*shlex.split(line)[1:]) for line in b[i].strip().splitlines()]
    commands(3)
    for name,idx in [('.gitignore',5),('README.md',6),('report.py',8),('check_report.py',9)]:
        save(project,name,b[idx])
    (project/'data').mkdir()
    save(project/'data','practice.json',b[7])
    for name in ('practice_tools.py','practice_io.py'): shutil.copyfile(study/name,project/name)
    run([sys.executable,'-m','venv','.venv'],project)
    assert powershell('pwsh',project,b[10]).splitlines() == ['记录数： 4','总体答对比例： 0.6','检查通过']
    commands(12)
    assert len(git('diff','--cached','--name-only').splitlines()) == 7
    commands(13)
    assert not git('status','--short')
    readme = project/'README.md'
    def append(text):
        with readme.open('a',encoding='utf8') as f: f.write('\n'+text)
    append(b[14])
    commands(15)
    append(b[16])
    flags,staged,working = commands(17)
    assert flags.rstrip() == 'MM README.md'
    assert b[14].strip() in staged and b[16].strip() not in staged
    assert '+'+b[16].strip() in working
    _,saved,flags = commands(18)
    assert b[14].strip() in saved and b[16].strip() not in saved
    assert flags.rstrip() == ' M README.md'
    _,_,flags,diff = commands(19)
    assert flags.rstrip() == ' M README.md' and '+'+b[16].strip() in diff
    commands(20)
    data = project/'data/practice.json'
    original = data.read_bytes()
    assert not git('status','--short')
    revised = original.replace(b'"question_count": 10',b'"question_count": 12',1)
    assert revised != original
    data.write_bytes(revised)
    git('add','data/practice.json')
    data.write_bytes(original)
    endpoints,staged,working = commands(21)
    assert not endpoints and git('status','--short').rstrip() == 'MM data/practice.json'
    for diff,before,after in [(staged,10,12),(working,12,10)]:
        lines = diff.splitlines()
        assert any(s.startswith('- ') and f'"question_count": {before}' in s for s in lines)
        assert any(s.startswith('+ ') and f'"question_count": {after}' in s for s in lines)
    assert json.loads(git('show',':data/practice.json'))[0]['question_count']==12
    assert powershell('pwsh',project,b[10]).splitlines() == ['记录数： 4','总体答对比例： 0.6','检查通过']
    git('restore','--staged','--','data/practice.json')
    assert not git('status','--short') and data.read_bytes()==original
    commands(22)
    save(project,'report.py',b[8].replace(b[23].rstrip(),b[24].rstrip()))
    percent = powershell('pwsh',project,b[10]).splitlines()
    assert percent == ['记录数： 4','总体答对百分比： 60.0%','检查通过']
    commands(25)
    assert '总体答对比例： 0.6' in powershell('pwsh',project,b[10])
    graph = commands(26)[-1]
    assert 'HEAD -> percent-display' in graph and '(main)' in graph and len(graph.splitlines()) == 4
    assert powershell('pwsh',project,b[28]).strip() == 'report'
    data.write_text('[]',encoding='utf8')
    assert '没有题目可计算比例' in powershell('pwsh',project,b[10])
    data.write_bytes(original)
    assert git('status','--short') == ''
    return dict(version=git('--version').strip(), tracked=len(git('ls-files').splitlines()),
                staged_and_unstaged='MM README.md', after_restore=flags.rstrip(), percent=percent,
                graph=[line.split(' ',2)[-1] for line in graph.splitlines()], empty_input=True, final_clean=True,
                staged_reversal=dict(status='MM data/practice.json',diff_head=endpoints,
                                     staged=staged,working=working,clean_after_unstage=True))


if __name__ == '__main__':
    with TemporaryDirectory() as scratch:
        tmp = Path(scratch)
        fs = filesystem(tmp)
        study = tmp/'路径 powershell/llm-study'
        outputs = dict(filesystem=fs, environment=environment(study),
                       programs=programming(study), git=version_control(tmp,study))
    result = dict(source_sha256=sources, **outputs)
    (HERE/'part02-workflow.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(json.dumps(outputs,ensure_ascii=False))
