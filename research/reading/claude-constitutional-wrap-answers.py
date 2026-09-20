"""Wrap the 18 completed answers without rewriting their text."""
from pathlib import Path
import re

directory = Path(__file__).with_name('claude-constitutional-drafts')
for name in ('model.md', 'paper.md', 'lab.md'):
    path = directory/name
    text = path.read_text(encoding='utf-8')
    if '<summary>展开解答</summary>' in text:
        assert text.count('<summary>展开解答</summary>') == 6
        continue
    text, count = re.subn(
        r'(?m)^\*\*解答：\*\*[^\n]+$',
        lambda match: '<details>\n<summary>展开解答</summary>\n\n'+match.group(0)+'\n\n</details>',
        text)
    assert count == 6, (name, count)
    path.write_text(text, encoding='utf-8')
    print(name, count)
