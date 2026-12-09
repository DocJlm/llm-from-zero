"""Static evidence for the backend translations. Never import or run their examples."""
import ast
from hashlib import sha256
import platform

LANGS=["en","de-de","es-es","fr-fr","ja-jp","ko-kr","ar-sa","vi-vn"]


def static_blocks(lines,fences):
    blocks=[]
    trees={}
    for (start,kind),(end,close) in zip(fences[::2],fences[1::2],strict=True):
        assert not close
        code="\n".join(lines[start:end-1])+"\n"
        block=dict(start=start,end=end,kind=kind,sha256=sha256(code.encode()).hexdigest())
        if kind=="python":
            try:
                tree=ast.parse(code)
                compile(code,"<example>","exec",dont_inherit=True)
            except SyntaxError as err:
                block.update(error=type(err).__name__,line=start+err.lineno)
            else:
                block.update(compiled=True)
                trees[start]=ast.increment_lineno(tree,start)
        blocks.append(block)
    return blocks,trees


def finish(result,count):
    examples=[b for ed in result["editions"].values() for b in ed["blocks"] if b["kind"]=="python"]
    passed=sum("compiled" in b for b in examples)
    assert len(examples)==count*len(LANGS) and passed==(count-1)*len(LANGS)
    result.update(python=platform.python_version(),snippets=len(examples),compiled=passed,
                  errors=len(examples)-passed)
