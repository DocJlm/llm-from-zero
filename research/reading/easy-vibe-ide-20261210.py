"""Trace each translated Markdown file to a fixed blob and map passages already read."""
from pathlib import Path
import hashlib
import json
import re
import sys
import runpy
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SNAPSHOT=ROOT/".references/datawhalechina/easy-vibe"


def document(entry):
    raw=(SNAPSHOT/entry["path"]).read_bytes()
    assert len(raw)==entry["bytes"] and hashlib.sha256(raw).hexdigest()==entry["sha256"]
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==entry["blob_sha"]
    lines=raw.decode("utf8").splitlines()
    full=[(i,t.strip()) for i,t in enumerate(lines,1) if t.strip()]
    widgets=[(n,t) for n,t in full if re.match("<[A-Z][A-Za-z]+ */>",t)]
    headings=[i for i,t in full if t.startswith("## ")]
    details=[i for i,t in full if t.startswith('<details ')]
    assert len(headings)==5 and len(widgets)==3 and len(details)==8
    scripts=[i for i,t in full if t in ('<script setup>','</script>')]
    assert len(scripts)==2
    code=lines[scripts[0]:scripts[1]-1]
    assert any('hashchange' in s and 'addEventListener' in s for s in code)
    normalized='\n'.join(s.strip() for s in code if s.strip() and not s.strip().startswith('//'))
    return dict(path=entry["path"],sha256=entry["sha256"],lines=len(lines),last=full[-1][0],
                nonempty=len(full),headings=headings,widgets=widgets,details=details,script_lines=scripts,script_no_comments=hashlib.sha256(normalized.encode()).hexdigest()),full


def verify():
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--easy-vibe.json").read_bytes())
    entries={r["path"]:r for r in manifest["files"]}
    source=json.loads((HERE/"easy-vibe-root-11.jsonl").read_text("utf-8-sig").splitlines()[2])
    assert source["status"]=="full_text_read" and source["commit"]==manifest["commit"]
    original=entries[source["path"]]
    canonical,_=document(original)
    notes=[json.loads(s) for s in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines()]
    assert len(notes)==9 and {r["path"] for r in notes}=={
        p for p in entries if p.endswith("/appendix/2-development-tools/ide-basics.md") and p!=source["path"]}
    editions=[]
    lookup={}
    for i,row in enumerate(notes):
        entry=entries[row["path"]]
        lang=entry["path"].split("/")[1]
        assert row["canonical_path"]==source["path"] and row["canonical_blob_sha"]==original["blob_sha"]
        assert all(row[k]==manifest[k] for k in ["repository","commit"])
        assert all(row[k]==entry[k] for k in ["path","blob_sha","bytes"])
        doc,lines=document(entry)
        assert str(doc["last"])+" 行" in row["read_scope"]
        assert [t for _,t in doc["widgets"]]==[t for _,t in canonical["widgets"]]
        mapped={}
        for j,(n,s) in enumerate(lines):
            if s in lookup:
                ref,pos,_=min(lookup[s],key=lambda pair:abs(j-pair[2]))
                mapped[n]=f"{ref}:{pos}"
        assert len(mapped)==row["matched_nonempty_lines"]
        if i<2:
            assert lang==["en","zh-tw"][i]
            for j,(n,s) in enumerate(lines):
                lookup.setdefault(s,[]).append((lang,n,j))
        editions.append(dict(**doc,shared=mapped,read_separately=len(lines)-len(mapped)))
    return dict(canonical=canonical,translations=editions,
                references=["https://code.visualstudio.com/docs/python/python-tutorial",
                            "https://code.visualstudio.com/docs/languages/javascript"],
                scope="核对微软教程中解释器单独安装、选择解释器与内置 JavaScript 支持的段落。行映射略空行及首尾空白。未执行上游代码、菜单、扩展或检查截图。")


def compare():
    book=runpy.run_path(str(HERE.parent/"first-edition-review/part02-workflow.py"))
    blocks=book["fences"]("python-install-environments")
    run=book["run"]
    cases=[]
    with TemporaryDirectory(prefix="同名脚本 对照 ") as tmp:
        root=Path(tmp)
        files={}
        interpreters={}
        for name in ("甲","乙"):
            project=root/name
            project.mkdir()
            run([sys.executable,"-m","venv","--without-pip",".venv"],project)
            exe=project/".venv/Scripts/python.exe"
            lines=book["powershell"]("pwsh",project,blocks[12]).splitlines()
            assert lines==[str(exe),"True"],lines
            interpreters[name]=exe
            source=blocks[14] if name=="甲" else blocks[14].replace("2 + 3","2 * 3")
            files[name]=book["save"](project,"hello.py",source)
        for label,exe in interpreters.items():
            for file,script in files.items():
                for cwd in [root,script.parent]:
                    actual=run([exe,"-E","-X","utf8",script],cwd).stdout.strip()
                    assert actual==blocks[17].strip().replace("5","5" if file=="甲" else "6")
                    cases.append(dict(exe=exe.relative_to(root).as_posix(),script=script.relative_to(root).as_posix(),
                                      cwd=cwd.relative_to(root).as_posix(),output=actual,
                                      file_sha256=hashlib.sha256(script.read_bytes()).hexdigest()))
    return dict(sources=book["sources"],python=sys.version.split()[0],windows=True,
                powerShell_checks={"甲":True,"乙":True},cases=cases,
                scope="仅在临时目录内创建两个无 pip 环境。用 202 节 PowerShell 命令对比路径和虚拟环境标记，再以绝对路径启动同名脚本。两环境来自同一 Python，未验证具体编辑器、软件包差异或其他系统。")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    report=verify()
    report["experiment"]=compare()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print([(d["path"].split("/")[1],d["read_separately"],len(d["shared"])) for d in report["translations"]])
