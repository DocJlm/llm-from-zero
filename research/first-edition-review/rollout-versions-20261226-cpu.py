"""Run the two argument orders shown in lesson 1111, with no network or files created."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import subprocess
import sys


def cpu():
    source = Path(__file__).resolve().parents[2]/'docs/zh-cn/course/11-reinforcement/rl-resource-costs.md'
    body = source.read_text(encoding='utf8')
    sample, = re.findall(r'```python\n(import asyncio\n.*?)\n```',body,re.S)
    a = 'answer("甲", version), answer("乙", version)'
    b = '("甲", 17), ("乙", 17)'
    assert sample.count(a)==sample.count(b)==1
    cases = []
    for reverse in [False, True]:
        code = sample
        first, second = ('乙','甲') if reverse else ('甲','乙')
        if reverse:
            code = code.replace(a,'answer("乙", version), answer("甲", version)').replace(b,'("乙", 17), ("甲", 17)')
        want = ["完成顺序 ['乙', '甲']",f"收齐的结果 [('{first}', 17), ('{second}', 17)]","更新后 18"]
        for _ in range(5):
            proc = subprocess.run([sys.executable,'-I','-B','-X','utf8','-'],input=code.encode(),
                                  capture_output=True,check=True,timeout=12)
            assert proc.stdout.decode().splitlines()==want and not proc.stderr
        cases.append(dict(reversed=reverse,times=5,lines=want,sha256=sha256(code.encode()).hexdigest()))
    return dict(python=platform.python_version(),cases=cases)


if __name__=='__main__':
    print(json.dumps(cpu(),ensure_ascii=False,indent=2))
