"""Create portable variants of archived maintenance scripts, without executing those scripts."""
import ast
import json
from pathlib import Path
import re

TOOLS = {
    'playwright-cli.js':'LLM_BOOK_PLAYWRIGHT_CLI',
    'agent-browser-win32-x64.exe':'LLM_BOOK_AGENT_BROWSER',
    'pdftoppm.exe':'LLM_BOOK_PDFTOPPM',
    'pdftotext.exe':'LLM_BOOK_PDFTOTEXT',
    'pdfinfo.exe':'LLM_BOOK_PDFINFO',
    'bin':'LLM_BOOK_POPPLER_BIN',
}
ALIAS = '_book_tool_os'
IMPORT = 'import os as '+ALIAS


def match(value, home):
    path = value.replace('\\','/')
    if not path.casefold().startswith(home.casefold()+'/'):
        return None
    if not path[len(home):].startswith(('/.cache/codex-runtimes/', '/AppData/Local/npm-cache/')):
        raise ValueError('Unrecognised tool prefix')
    key = TOOLS[Path(path).name.lower()]
    return key, value[len(home):]


def expr(spec, embedded=False):
    key, suffix = spec
    lib = "__import__('os')" if embedded else ALIAS
    base = lib+".path.expanduser('~')"
    if suffix.startswith('/'):
        base += r".replace('\\', '/')"
    return "("+lib+".environ.get("+repr(key)+") or "+base+" + "+repr(suffix)+")"


def span(node, lines, starts):
    return (starts[node.lineno-1]+node.col_offset,starts[node.end_lineno-1]+node.end_col_offset)


def portable_python(data, home):
    # AST locations are UTF-8 byte offsets. Replace only the corresponding literals.
    bom = b'\xef\xbb\xbf' if data.startswith(b'\xef\xbb\xbf') else b''
    source = data[len(bom):]
    lines = source.splitlines(keepends=True)
    starts = [0]
    for line in lines:
        starts.append(starts[-1]+len(line))
    tree = ast.parse(source)
    assert not any(isinstance(v, ast.Name) and v.id == ALIAS for v in ast.walk(tree))
    edits, roles, fragments = [], [], 0
    for node in ast.walk(tree):
        if not isinstance(node,ast.Constant) or not isinstance(node.value,str):
            continue
        value = node.value
        spec = match(value,home)
        if spec:
            replacement = expr(spec)
            roles.append(spec[0])
        elif home.lower() in value.replace('\\','/').lower():
            # Two scripts generate source fragments. Keep resolution in the generated program.
            pat = re.compile(r"""r?(['"])([A-Za-z]:/Users/[^'"\r\n]+)\1""")
            def rewrite(m):
                command = match(m[2],home)
                if command:
                    roles.append(command[0])
                    return expr(command,True)
                return m[0]
            changed = pat.sub(rewrite,value)
            assert changed != value
            fragments += 1
            replacement = repr(changed)
        else:
            continue
        start,end = span(node,lines,starts)
        assert ast.literal_eval(source[start:end].decode()) == value
        edits.append((start,end,replacement.encode()))
    assert edits and len(roles) == len(edits)
    if len(edits)>fragments:
        for node in tree.body:
            if isinstance(node,ast.ImportFrom) and node.module == '__future__':
                continue
            if isinstance(node,ast.Expr) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str):
                continue
            first_line = min([node.lineno]+[n.lineno for n in getattr(node,'decorator_list',[])])
            start = starts[first_line-1]
            newline = b'\r\n' if lines[first_line-1].endswith(b'\r\n') else b'\n'
            edits.append((start,start,IMPORT.encode()+newline))
            break
    result = source
    for start,end,raw in sorted(edits,reverse=True):
        result = result[:start]+raw+result[end:]
    # Reversing every patch (including length changes) must recover the exact bytes.
    recovered = result
    for start,end,raw in sorted(edits):
        assert recovered[start:start+len(raw)] == raw
        recovered = recovered[:start]+source[start:end]+recovered[start+len(raw):]
    assert recovered == source
    compile(bom+result,'<maintenance-copy>','exec')
    assert home.lower() not in result.decode().replace('\\','/').lower()
    return bom+result,roles,fragments


def portable_node(data,home):
    script = data.decode()
    paths = re.findall(r"""(['"])([^'"\r\n]+)\1""", script)
    literal, = [(q,v) for q,v in paths if match(v,home)]
    key, suffix = match(literal[1],home)
    assert key == 'LLM_BOOK_PLAYWRIGHT_CLI' and suffix.startswith('/')
    lookup = 'process.env.'+key+' || _bookHome() + '+json.dumps(suffix)
    old = literal[0]+literal[1]+literal[0]
    assert script.count(old)==1 and '_bookHome' not in script
    assert 'fs.existsSync('+old+')' in script
    prefix = "import {homedir as _bookHome} from 'node:os'\n"
    result = prefix+script.replace(old,lookup)
    assert result[len(prefix):].replace(lookup,old)==script and home.lower() not in result.lower()
    return result.encode(),[key],0
