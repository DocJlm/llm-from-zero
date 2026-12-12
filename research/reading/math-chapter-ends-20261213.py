"""Verify the two PDF boundaries and small algebra checks. No source pages are distributed."""
from hashlib import sha1,sha256
import json
import math
from pathlib import Path
import re

import fitz
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT/".references/datawhalechina/math-for-ai"
EN = ROOT/".references/math-404-20261213/mml-book.pdf"
MAN = ROOT/"research/manifests/datawhalechina--math-for-ai.json"


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def boundary():
    m = json.loads(MAN.read_bytes())
    assert m["tree_complete"] and m["commit"]=="8a73d6b3c037981f575b877c77b7c7eda9ea32cc"
    manifest = {r["path"]:r for r in m["files"]}
    sidebar = (SRC/"docs/_sidebar.md").read_text("utf8")
    docs = []
    for chapter,last in [(8,6),(10,8)]:
        folder = f"docs/ch{chapter}/"
        files = sorted(k for k in manifest if k.startswith(folder) and k.endswith(".md"))
        stem = folder+"ch"+str(chapter)
        assert files==[stem+".md"]+[stem+"_"+str(i)+".md" for i in range(1,last+1)]
        assert files==["docs/"+k for k in re.findall(r"\((ch"+str(chapter)+r"/[^)]+\.md)\)",sidebar)]
        docs.extend(files)
    hashes = {}
    for name in ["README.md","docs/_sidebar.md","math-for-ai.pdf",*docs]:
        raw = (SRC/name).read_bytes()
        assert len(raw)==manifest[name]["bytes"]
        assert sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==manifest[name]["blob_sha"]
        hashes[name] = sha256(raw).hexdigest()
    assert digest(EN)=="3f87b70c64a35d30ec4e565b4d5cfd18fe913002d3b3bed44691c7d0838911bc"
    with fitz.open(SRC/"math-for-ai.pdf") as zh, fitz.open(EN) as en:
        assert (len(zh),len(en))==(518,417)
        pages = []
        for n in (391,468):
            assert zh[n-1].get_text().strip()=="404 - Not found"
            assert "习题" in zh[n-2].get_text()
            pages.append(n)
        ex = [i for _,s,i in en.get_toc() if s=="Exercises"]
        assert ex==[70,102,143,176,228,253]
        starts = [i for depth,s,i in en.get_toc() if depth==2 and re.match(r"^(8|9|10|11) ",s)]
        assert starts==[257,295,323,354]
        assert "8.49" in en[293].get_text() and "Linear Regression" in en[294].get_text()
        assert "Further Reading" in en[352].get_text() and "Gaussian Mixture" in en[353].get_text()
        assert "任意正交矩阵" in "".join(zh[464].get_text().split())
    return dict(commit=m["commit"],git_blobs_checked=hashes,zh_404=pages,
                zh_render_review=[390,391,392,465,467,468,469],en_sha256=digest(EN),
                en_render_review=[293,294,295,*range(348,355)],en_exercise_bookmarks=ex,chapter_starts=starts)


def checks():
    # Two independent ways to compute the posterior, with z in R^2 and x in R^3.
    B = np.array([[2.,0.],[0.,1.],[0.,0.]])
    R = np.array([[0.,-1.],[1.,0.]])
    assert np.array_equal(R.T@R,np.eye(2))
    assert np.array_equal(B@B.T,(B@R)@(B@R).T)
    assert not np.allclose(R,R.T) and R[0,0]==0
    C = B@B.T+np.eye(3)
    V = np.eye(2)-B.T@np.linalg.solve(C,B)
    M = B.T@B+np.eye(2)
    assert np.allclose(V,np.linalg.inv(M)) and np.allclose(V,np.diag([.2,.5]))
    rows = []
    for x in np.array([[0.,0.,0.],[5.,2.,0.],[5.,2.,10.]]):
        mean = B.T@np.linalg.solve(C,x)
        assert np.allclose(mean,np.linalg.solve(M,B.T@x))
        radius = float(x@np.linalg.solve(C,x))
        rows.append(dict(x=x.tolist(),posterior_mean=mean.tolist(),mahalanobis_squared=radius))
    assert [r["mahalanobis_squared"] for r in rows]==[0,7,107]
    assert rows[1]["posterior_mean"]==rows[2]["posterior_mean"]
    # An invertible change to the hidden coordinates leaves reconstruction unchanged.
    axes = np.eye(3)[:,:2]
    scale = np.diag([2.,.5])
    encoder = scale@axes.T
    decoder = axes@np.linalg.inv(scale)
    assert np.array_equal(decoder@encoder,axes@axes.T)
    assert not np.array_equal(encoder@encoder.T,np.eye(2))
    gap = {str(n):.5*math.log(n)-1 for n in (7,8)}
    assert gap["7"]<0<gap["8"]
    return dict(bic_minus_aic_penalty_per_parameter=gap,loading=B.tolist(),rotation=R.tolist(),
                fixed_posterior_covariance=V.tolist(),observations=rows,
                encoder=encoder.tolist(),decoder=decoder.tolist())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    result = dict(source=boundary(),examples=checks(),checker=digest(Path(__file__)),
                  numpy=np.__version__,pymupdf=fitz.VersionBind)
    path = Path(__file__).with_suffix(".json")
    output = (json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode()
    if path.exists():
        assert path.read_bytes()==output
    else:
        with path.open("xb") as file:
            file.write(output)
    print(result["source"]["zh_404"],result["examples"]["observations"])
