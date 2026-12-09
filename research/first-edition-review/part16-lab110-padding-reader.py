"""Download the 17-of-24 task from the built course, validate the table and replay the gradients."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

common = import_module("part16-lab109-step-reader")
browser = import_module("part16-lab110-browser")
HERE = Path(__file__).resolve().parent
LAB = Path("labs/110-diffusion-transformer")
REPORT = Path("research/first-edition-review/part16-lab110-padding.json")


def download(cli,dest):
    command=["node",cli,"-s=dit-padding"]
    js="""async page=>{
      const errors=[],views=[];
      page.on('pageerror',e=>errors.push(e.message));
      for(const width of [360,1280]){
        await page.setViewportSize({width,height:900});
        await page.goto(ENTRY+'#dit-padding');
        const section=page.locator('#dit-padding');
        await section.waitFor();
        const table=page.locator('table').filter({hasText:'除以 17 的相对误差'});
        await table.scrollIntoViewIfNeeded();
        const cells=await table.evaluate(t=>Array.from(t.tBodies[0].rows,r=>[
          r.cells[0].innerText,r.cells[1].querySelector('annotation').textContent,r.cells[2].innerText
        ]));
        const sizes=await page.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);
        if(sizes[0]>sizes[1]+1)throw Error('page overflow');
        const [d]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载填充与分母对照',exact:true}).click()]);
        await d.saveAs(DEST+'/'+width+'/dit-padding.zip');
        await page.getByRole('link',{name:'第 8.7 节的基础 DiT',exact:true}).click();
        await page.waitForURL('**#dit-initialization-probe');
        await page.locator('.dit-probe .rows').waitFor();
        await page.goBack();
        await page.waitForURL('**#dit-padding');
        views.push({width,sizes,cells});
      }
      return {views,errors};
    }""".replace("ENTRY",json.dumps(browser.ENTRY)).replace("DEST",json.dumps(dest.resolve().as_posix()))
    try:
        subprocess.run(command+["open",browser.ENTRY],capture_output=True,timeout=100,check=True)
        proc=subprocess.run(command+["run-code",js],capture_output=True,timeout=300)
        out=proc.stdout.decode("utf8","replace").replace("\r\n","\n")
        if proc.returncode or "### Error" in out or "### Result\n" not in out:
            raise RuntimeError((out+proc.stderr.decode("utf8","replace"))[-2500:])
        result=json.JSONDecoder().raw_decode(out.split("### Result\n",1)[1].lstrip())[0]
    finally:
        subprocess.run(command+["close"],capture_output=True,timeout=60)
    assert not result["errors"] and [v["width"] for v in result["views"]]==[360,1280]
    summary=common.read(HERE/"part16-lab110-padding.json")
    rows=[r for r in summary["records"] if r["model"]=="D64-L4-P2"]
    assert [r["micro"] for r in rows]==[24,2]
    expected=[[title,f'{row["correct"]["relative_l2"]*1e7:.2f}'+r'\times10^{-7}',
               f'{row["wrong"]["relative_l2"]:.2%}'] for row,title in zip(rows,("整批 24 个","每次 2 个，累积 12 次"),strict=True)]
    for view in result["views"]:
        assert view["cells"]==expected,(view["cells"],expected)
        path=dest/str(view["width"])/"dit-padding.zip"
        assert sha256(path.read_bytes()).hexdigest()==common.read(HERE/"part16-lab110-padding-bundle.json")["sha256"]
    return result


def replay(dest):
    archive=dest/"360"/"dit-padding.zip"
    with TemporaryDirectory(prefix="dit-padding-") as tmp:
        root=Path(tmp)
        package=common.unpack(archive,HERE/"part16-lab110-padding-bundle.json",root)
        common.run_from(root,LAB/"d_padding.py","--out","my-padding.json")
        fresh=common.read(root/"my-padding.json")
        assert fresh["valid"]==17 and fresh["slots"]==24 and fresh["updates"]==0 and fresh["comparisons"]==2
        expected=[r for r in common.read(root/REPORT)["records"] if r["model"]=="D64-L4-P2"]
        assert fresh["records"]==expected
        for row in fresh["records"]:
            assert row["correct"]["outside"]==0 and row["wrong"]["outside"]==4677
            assert row["matched_saved"] and row["changed_padding_same_gradient"]
        return dict(archive=package,replayed=fresh)


if __name__=="__main__":
    dest=Path(sys.argv[2])
    dest.mkdir(exist_ok=True,parents=True)
    proof=dict(production=download(sys.argv[1],dest),reader=replay(dest))
    (HERE/"part16-lab110-padding-reader.json").write_bytes((json.dumps(proof,indent=2)+"\n").encode())
    print(proof)
