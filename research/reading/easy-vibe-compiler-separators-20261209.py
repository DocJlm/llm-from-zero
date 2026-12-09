"""Check punctuation in the Arabic compiler translation, without running upstream code."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[2]
source = 'docs/ar-sa/appendix/1-computer-fundamentals/compilers.md'
manifest = json.loads((root/'research/manifests/datawhalechina--easy-vibe.json').read_bytes())
member, = [row for row in manifest['files'] if row['path'] == source]
raw = (root/'.references/datawhalechina/easy-vibe'/source).read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == member['blob_sha']
lines = raw.decode('utf8').splitlines()
items = []
for line, codepoint in [(99, 0x060c), (130, 0x002c)]:
    assert chr(codepoint) in re.findall(r'`([^`]+)`', lines[line-1])
    # Only one fixed punctuation mark varies. Neither input is evaluated.
    sample = f'const widths = [16{chr(codepoint)}32];'
    proc = subprocess.run(['node', '--check', '-'], input=sample.encode(), capture_output=True)
    assert (proc.returncode == 0) == (codepoint == 0x002c)
    if proc.returncode:
        assert b'SyntaxError' in proc.stderr
    items.append(dict(line=line, codepoint=f'U+{codepoint:04X}', snippet=sample, exit=proc.returncode,
                      syntax_error=b'SyntaxError' in proc.stderr))
data = dict(commit=manifest['commit'], blob=member['blob_sha'], path=source,
            node=subprocess.check_output(['node','--version'], text=True).strip(),
            command='node --check -', scope='two authored inputs, syntax only', cases=items)
print(data)
Path(__file__).with_suffix('.json').write_bytes((json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode())
