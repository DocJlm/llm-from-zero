"""Package the eight reinforcement-learning labs and their recorded inputs."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAME='reinforcement-experiments'
PUBLIC=ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
START="""第十一编的八个实验
只用 Python 标准库的两步练习可先运行 python labs/59-advantage-estimators/episode_stop.py，操作说明见 Lab59 的 README.md。
从解压后包含 labs 和 research 的目录运行命令。Lab58–61、65 使用 CPU 版 PyTorch；复核固定环境使用 Python 3.12.10 和 PyTorch 2.8.0+cpu。Lab62–64 的主实验用 Python 标准库即可运行。
Lab58 策略梯度树；Lab59 优势估计；Lab60 策略散度；Lab61 PPO 裁剪；Lab62 组内相对目标；Lab63 答案验证器；Lab64 测试时选择；Lab65 小模型按奖励训练。
从最小的策略梯度树开始。已安装 PyTorch 的读者可按下面三行查看版本、生成自己的记录、检查同一份新记录。my-run 必须是尚不存在的目录。
python -c "import platform, torch; print(platform.python_version(), torch.__version__)"
python labs/58-policy-gradient-tree/run_lab.py --output-dir labs/58-policy-gradient-tree/outputs/my-run
python labs/58-policy-gradient-tree/verify_saved.py labs/58-policy-gradient-tree/outputs/my-run
只有 Python 3.12.10 与 PyTorch 2.8.0+cpu 同时匹配时，才用以下命令严格核对书中记录。
python labs/58-policy-gradient-tree/verify_saved.py labs/58-policy-gradient-tree/outputs/cpu-formal-v1
打开各实验 README.md 可查看重算命令，给新运行指定尚不存在的目录。Lab65 的新运行目录请建在包内，便于检查点和报告按相对路径核验。
"""


def members():
    reading = [
        'gae-course-lab59-design.md', 'gae-course-lab59-approval.md',
        'kl-course-approval.md', 'kl-course-lab60-behavior-v1/summary.json', 'kl-course-lab60-design.md',
        'ppo-course-lab61-design.md', 'ppo-course-lab61-fixture.json',
        'ppo-course-lab61-approval.md', 'ppo-course-design-freeze.json',
        'grpo-course-design-freeze-v2.json', 'grpo-course-design-fixture.json',
        'grpo-course-root-approval.md', 'grpo-course-maintenance-run-plan-v2.json',
        'grpo-course-run-plan.json', 'verifier-course-design.md',
        'rl-training-course-design.md', 'rl-training-course-reuse-and-resume.md',
        'rl-training-course-fixture-draft.json', 'rl-training-course-data-draft.json',
        'rl-training-course-root-approval.md',
    ]
    paths = [ROOT/name for name in ['LICENSE.md', 'THIRD_PARTY_NOTICES.md', 'labs/28-transformer-block/decoder.py']]
    paths.extend(ROOT/'research/reading'/name for name in reading)
    archives = {
        58: ['outputs/cpu-formal-v1'], 59: ['outputs/cpu-formal-v2'],
        60: ['outputs/cpu-formal-v1'], 61: ['archived-source/cpu-formal-v1', 'outputs/cpu-formal-v1'],
        62: ['archived-source/cpu-formal-v1', 'outputs/cpu-formal-v1'],
        63: ['archived-source/cpu-formal-v1', 'outputs/cpu-formal-v1'],
        64: ['archived-docs', 'outputs/formal-v1'], 65: ['results/reference-v1'],
    }
    for number, subdirectories in archives.items():
        lab = next((ROOT / 'labs').glob(f'{number}-*'))
        paths.extend(f for f in lab.iterdir() if f.is_file() and f.suffix in {'.py', '.json', '.md', '.txt'})
        for subdirectory in subdirectories:
            directory = lab / subdirectory
            assert directory.is_dir(), directory
            paths.extend(f for f in directory.rglob('*') if f.is_file() and '__pycache__' not in f.parts)
    return {p.relative_to(ROOT).as_posix():p.read_bytes() for p in paths}


if __name__=='__main__':
    files=members()
    files['START.txt']=START.encode()
    PUBLIC.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(PUBLIC,'w') as z:
        for path,raw in sorted(files.items()):
            entry=ZipInfo(NAME+'/'+path,(2026,11,15,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644 << 16
            z.writestr(entry,raw,compress_type=ZIP_DEFLATED)
    with ZipFile(PUBLIC) as z:
        assert z.testzip() is None
        assert {n.partition('/')[2]:z.read(n) for n in z.namelist()}==files
    result=dict(archive=PUBLIC.relative_to(ROOT).as_posix(),bytes=PUBLIC.stat().st_size,
                sha256=sha256(PUBLIC.read_bytes()).hexdigest(),members={k:sha256(v).hexdigest() for k,v in sorted(files.items())})
    (HERE/'part11-bundle.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(result['bytes'],len(files),result['sha256'])
