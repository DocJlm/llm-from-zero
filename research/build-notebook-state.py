"""Author and execute the original notebook; do not manufacture saved outputs."""
import asyncio
import json
from pathlib import Path
import subprocess
import sys

import nbformat
from nbclient import NotebookClient
from nbconvert import HTMLExporter
from jupyter_client import KernelManager

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "labs/06-notebook-state"

def markdown(key, text):
    return nbformat.v4.new_markdown_cell(text, id=key)

def code(key, text):
    return nbformat.v4.new_code_cell(text, id=key)

cells = [
    markdown("intro", """# 同一页代码，为什么算出两个结果

本实验让你观察：**文件里保存的代码、屏幕上保存的输出、内核里此刻的变量，是三件事。**

先按从上到下的顺序运行。后半段用本书原创的四条练习记录生成报告；没有训练或调用模型。文件附带的是一次完整运行的真实输出，重新执行时应自行核对。"""),
    markdown("setup", """## 准备

在仓库根目录安装 `labs/06-notebook-state/requirements.txt`，运行 `python -X utf8 -m jupyterlab`。

使用 Python 内核。第一次阅读可以看保存输出；开始实验时选择 **Kernel → Restart Kernel and Run All Cells…**。默认路径支持从仓库根目录或本 Notebook 文件所在目录运行。"""),
    markdown("a-note", """## 1. 先算一次答对比例

下面两个代码单元分开执行。第一个定义输入，第二个计算结果。"""),
    code("a-input", "total_questions = 10\ncorrect = 8\nprint('题数：', total_questions, '答对：', correct)"),
    code("b-ratio", "accuracy = correct / total_questions\nprint('答对比例：', accuracy)"),
    markdown("c-note", """## 2. 改输入，不会自动重算已有结果

运行下面一格。注意两个数分别是什么：`correct` 已改为9，`accuracy` 仍保留前一次计算得到的数。Python变量没有自动变成电子表格公式。"""),
    code("c-change", "correct = 9\nprint('新的答对数：', correct)\nprint('先前算出的比例：', accuracy)"),
    markdown("d-note", "重新执行除法，才得到新比例。"),
    code("d-recalculate", "accuracy = correct / total_questions\nprint('重新计算的比例：', accuracy)"),
    markdown("order-exercise", """### 自己改变一次顺序

在运行完第2节后，回到第1节，只重跑“计算比例”那一格。此刻应得到0.9，尽管上方输入格文字仍写着 `correct = 8`。再运行输入格与计算格，才会回到0.8。

页面上下位置不是执行顺序。左侧编号能帮助观察顺序，但也不能独自证明整个实验可复现。做完手动实验后，再重启并运行全部。"""),
    markdown("list-note", """## 3. 重复执行，可能重复改变数据

先创建空列表，再添加一次访问记录。单独重跑添加那格，长度会继续增加；重跑初始化格才把它重新设为空列表。"""),
    code("list-init", "visits = []"),
    code("list-append", "visits.append('打开笔记')\nprint('访问次数：', len(visits))"),
    markdown("load-note", """## 4. 回到练习记录检查器

从lab04导入已有函数，读取同一份四条虚构记录。下面明确处理两种启动目录；如果找不到目录，停止并报告，不凭空生成替代数据。

`sys.path` 是Python查找模块的路径列表。我们把已经审读过的本地lab04目录加入本次内核的列表，不修改系统安装，也不联网。"""),
    code("load-records", """import json
from pathlib import Path
import sys

current = Path.cwd().resolve()
if (current / 'labs/04-practice-audit').is_dir():
    project_root = current
elif current.name == '06-notebook-state' and current.parent.name == 'labs':
    project_root = current.parents[1]
else:
    raise RuntimeError('请从仓库根目录或labs/06-notebook-state目录运行内核')

audit_folder = project_root / 'labs/04-practice-audit'
if not audit_folder.is_dir():
    raise FileNotFoundError('缺少lab04，请使用完整仓库')
if str(audit_folder) not in sys.path:
    sys.path.insert(0, str(audit_folder))

from practice_io import load_records_jsonl
from practice_tools import summarize

records = load_records_jsonl(audit_folder / 'data/practice.jsonl')
print('读入记录数：', len(records))
print('记录编号：', [record['id'] for record in records])"""),
    markdown("summary-note", """## 5. 同一份数据，两个达标门槛

先保留默认门槛0.8的完整统计，再把门槛改成0。比较达标次数与答对比例：只有前者应改变。"""),
    code("default-summary", "report = summarize(records, target_rate=0.8)\nprint(json.dumps(report, ensure_ascii=False, indent=2))"),
    code("threshold-comparison", """zero_report = summarize(records, target_rate=0)
print('门槛0.8：达标', report['met_count'], '次，答对比例', report['accuracy'])
print('门槛0：达标', zero_report['met_count'], '次，答对比例', zero_report['accuracy'])"""),
    markdown("checks-note", """## 6. 核对，再保存

四条输入总计28道答对题、40道题，比例0.7。下面检查这些可手算的量，并确认改变门槛没有改变输入。

如果你此前有意乱序或修改了数据，先恢复代码，再重启并从头运行。只清空输出不会清空内核变量；只保存文件也不会重新执行。"""),
    code("checks", """assert len(records) == 4
assert sum(record['correct'] for record in records) == 28
assert sum(record['question_count'] for record in records) == 40
assert report['accuracy'] == 28 / 40
assert report['met_count'] == 2
assert zero_report['met_count'] == 4
assert zero_report['accuracy'] == report['accuracy']
assert [record['id'] for record in records] == ['r001', 'r002', 'r003', 'r004']
print('检查通过：4条记录，28/40=0.7；改变门槛不改变答对比例')"""),
    markdown("next", """## 把同样的计算交给脚本

在终端运行 `python -X utf8 labs/06-notebook-state/report_from_script.py`，逐字段比较默认门槛报告。这个脚本每次从新进程开始，直接复用lab04函数；Notebook用于试算和解释，不应另外维护一套不同的统计规则。

接着试一个问题：如果只删掉定义 `records` 的格，再保留旧输出，页面看起来仍可能正常。重启后运行全部会怎样？它应暴露缺失依赖，而不是自动恢复已删除的变量。

数据来自本书lab04原创虚构记录。来源与软件资料见课程正文；Notebook没有读入外部个人数据。"""),
]

def run_notebook(notebook, cwd):
    km = KernelManager(kernel_name="python3")
    km.kernel_spec.argv = [sys.executable, "-X", "utf8", "-m", "ipykernel_launcher", "-f", "{connection_file}"]
    client = NotebookClient(notebook, km=km, timeout=60, allow_errors=False,
                            record_timing=False, resources={"metadata": {"path": str(cwd)}})
    try:
        return client.execute()
    finally:
        if km.has_kernel:
            km.shutdown_kernel(now=True)
        km.cleanup_resources()

def main():
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    notebook = nbformat.v4.new_notebook(cells=cells, metadata={
        "kernelspec": {"display_name": "Python 3 (ipykernel)", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
    })
    nbformat.validate(notebook)
    executed = run_notebook(notebook, FOLDER)
    nbformat.validate(executed)
    code_cells = [cell for cell in executed.cells if cell.cell_type == 'code']
    assert [cell.execution_count for cell in code_cells] == list(range(1, len(code_cells) + 1))
    outputs = {cell.id: ''.join(out.get('text', '') for out in cell.outputs) for cell in code_cells}
    assert '先前算出的比例： 0.8' in outputs['c-change']
    assert '重新计算的比例： 0.9' in outputs['d-recalculate']
    assert '访问次数： 1' in outputs['list-append']
    assert '检查通过' in outputs['checks']
    script = subprocess.run([sys.executable, '-X', 'utf8', str(FOLDER / 'report_from_script.py')],
                            cwd=ROOT, capture_output=True, text=True, encoding='utf-8', check=True)
    assert json.loads(script.stdout) == json.loads(outputs['default-summary'])

    # A new kernel cannot recover an input from a saved cell output.
    missing = nbformat.v4.new_notebook(cells=[code('missing-input', 'print(correct / total_questions)')])
    from nbclient.exceptions import CellExecutionError
    try:
        run_notebook(missing, FOLDER)
    except CellExecutionError as error:
        assert 'NameError' in str(error)
    else:
        raise AssertionError('Fresh kernel unexpectedly retained earlier variables')

    destination = FOLDER / 'practice-notebook.ipynb'
    nbformat.write(executed, destination)
    exporter = HTMLExporter(template_name='lab', mathjax_url='', require_js_url='')
    html, _ = exporter.from_notebook_node(executed)
    (ROOT / 'research/notebook-state-preview.html').write_text(html, encoding='utf-8')
    result = {"python": sys.version.split()[0], "cells": len(executed.cells),
              "executed_code_cells": len(code_cells), "clean_top_to_bottom": True,
              "script_summary_equal": True, "fresh_kernel_missing_input": "NameError as expected",
              "visual_review": "pending", "network_calls_in_notebook": 0}
    (ROOT / 'research/notebook-state-validation.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
