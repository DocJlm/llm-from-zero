from pathlib import Path, PurePosixPath
import subprocess, zipfile, hashlib, json, difflib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/seed-prover-primary-v1'
out=C/'published-putnam2025';out.mkdir(exist_ok=True)
members=[]
with zipfile.ZipFile(C/'repo/SeedProver-1.5/Putnam2025.zip') as z:
    for info in z.infolist():
        if info.is_dir() or info.filename.startswith('__MACOSX/'):continue
        name=PurePosixPath(info.filename)
        assert not name.is_absolute() and '..' not in name.parts and name.parts[0]=='Putnam2025'
        target=out.joinpath(*name.parts[1:]);assert target.resolve().is_relative_to(out.resolve())
        raw=z.read(info);target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():assert target.read_bytes()==raw
        else:
            with target.open('xb') as f:f.write(raw)
        members.append({'path':target.relative_to(R).as_posix(),'archive_member':info.filename,
                        'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'read':False,'compiled':False})
text=C/'extracted/prover15-repo-utf8.txt'
assert not text.exists()
subprocess.run([r'C:/Program Files/Git/mingw64/bin/pdftotext.exe','-enc','UTF-8','-layout',str(C/'repo/SeedProver-1.5/SeedProver-1.5.pdf'),str(text)],check=True)
arxiv=(C/'extracted/seed-prover15-v1/full.txt').read_text('utf-8').splitlines()
repo=text.read_text('utf-8').splitlines()
diff=list(difflib.unified_diff(arxiv,repo,fromfile='arxiv-v1',tofile='repo',n=2))
(C/'repo-paper-text.diff').write_text('\n'.join(diff)+'\n',encoding='utf-8')
summary={'extracted_members':members,'extraction_is_not_reading':True,
    'paper_text_comparison':{'canonical_text_lines':len(arxiv),'repo_text_lines':len(repo),
        'unified_diff_lines':len(diff),'identical':arxiv==repo,
        'derived_text_sha256':hashlib.sha256(text.read_bytes()).hexdigest()}}
(D/'followups-preparation.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'members':len(members),**summary['paper_text_comparison']}))
