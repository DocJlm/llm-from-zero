"""Compare four printed rows to actual CPU windows and recount the production download offline."""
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
DATA = Path("research/first-edition-review/part16-lab110")
SCRIPT = Path("labs/110-diffusion-transformer/d_read_windows.py")
MANIFEST = HERE/"part16-lab110-profile-bundle.json"


def download(cli, dest):
    command = ["node", cli, "-s=dit-profile"]
    js = """async page=>{
      const errors=[],views=[];
      page.on('pageerror',e=>errors.push(e.message));
      for (const width of [360,1280]) {
        await page.setViewportSize({width,height:920});
        await page.goto(ENTRY+'#dit-profile');
        await page.locator('#dit-profile').waitFor();
        const table=page.locator('table').filter({hasText:'工作集 MiB'});
        await table.scrollIntoViewIfNeeded();
        const cells=await table.evaluate(t=>Array.from(t.tBodies[0].rows,r=>Array.from(r.cells,c=>c.innerText)));
        const sizes=await table.evaluate(t=>[document.documentElement.scrollWidth,innerWidth,t.scrollWidth,t.clientWidth]);
        if(sizes[0]>sizes[1]+1)throw Error('page overflow');
        const [d]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载计时原件与复算脚本',exact:true}).click()]);
        await d.saveAs(DEST+'/'+width+'/dit-profile.zip');
        await page.getByRole('link',{name:'第 7 步断点实验',exact:true}).click();
        await page.waitForURL('**#dit-checkpoint-replay');
        await page.locator('.dit-resume .matrix').waitFor();
        await page.goBack();
        await page.waitForURL('**#dit-profile');
        views.push({width,sizes,cells});
      }
      return {views,errors};
    }""".replace("ENTRY",json.dumps(browser.ENTRY)).replace("DEST",json.dumps(dest.resolve().as_posix()))
    try:
        subprocess.run(command+["open", browser.ENTRY], capture_output=True, check=True, timeout=100)
        proc = subprocess.run(command+["run-code", js], capture_output=True, timeout=300)
        out = proc.stdout.decode("utf8","replace").replace("\r\n","\n")
        if proc.returncode or "### Error" in out or "### Result\n" not in out:
            raise RuntimeError((out+proc.stderr.decode("utf8","replace"))[-2600:])
        result = json.JSONDecoder().raw_decode(out.split("### Result\n",1)[1].lstrip())[0]
    finally:
        subprocess.run(command+["close"], capture_output=True, timeout=60)
    assert not result["errors"] and [r["width"] for r in result["views"]] == [360, 1280]
    expected = common.read(MANIFEST)["sha256"]
    for view in result["views"]:
        assert sha256((dest/str(view["width"])/"dit-profile.zip").read_bytes()).hexdigest() == expected
    return result


def verify(archive, views):
    with TemporaryDirectory(prefix="dit05-") as tmp:
        root = Path(tmp)
        package = common.unpack(archive, MANIFEST, root)
        cmd = [sys.executable, "-B", "-S", "-X", "utf8", str(SCRIPT)]
        expected = []
        for model, title, options in (("D64-L4-P2","基础 DiT",[]), ("AE","自编码器",["--model","AE","--csv","my.csv"])):
            result = json.loads(subprocess.check_output(cmd+options, cwd=root))
            assert result["verified_windows"] == 96 and result["new_updates"] == 0
            assert result["measured_presentations"] == 115200
            assert [x["microbatch"] for x in result["profiles"]] == [24,2]
            for profile, label in zip(result["profiles"], ("整批","分批"), strict=True):
                assert profile["model"] == model and profile["microbatch"]*profile["accumulation"] == 24
                expected.append([title+(" " if model!="AE" else "")+label, f'{profile["median_samples_per_second"]:.2f}',
                                 f'{profile["max_sampled_step_bytes"]/2**20:.2f}'])
        for view in views:
            assert view["cells"] == expected, (view,expected)
        saved = (root/DATA/"d05-summary/windows.csv").read_bytes()
        assert saved == (root/"my.csv").read_bytes()

        def reject(marker, *args):
            attempt = subprocess.run(cmd+list(args), capture_output=True, cwd=root)
            assert attempt.returncode != 0 and marker in attempt.stderr, attempt.stderr

        reject(b"FileExistsError","--csv","my.csv")
        assert saved == (root/"my.csv").read_bytes()
        reject(b"Choose a model", "--model", "unknown")
        source = root/DATA/"d05-v2/D05-D64-L4-P2--B-cpu-full--fp32/repeat-1/timings.json"
        timing = common.read(source)
        assert timing["measured"]["wall_ns"] == 1653875300
        timing["measured"]["wall_ns"] += 1
        source.write_bytes(json.dumps(timing).encode())
        reject(b"repeat-1/timings.json")
        return dict(package=package, windows=96, identical_table=True, table_sha256=sha256(saved).hexdigest(),
                    rejected=["overwrite", "unknown_model", "changed_timing_file"], new_updates=0)


if __name__ == "__main__":
    dest = Path(sys.argv[2])
    dest.mkdir(exist_ok=True,parents=True)
    report = download(sys.argv[1], dest)
    report["reader"] = verify(dest/"360/dit-profile.zip", report["views"])
    (HERE/"part16-lab110-profile-reader.json").write_bytes((json.dumps(report,indent=2,ensure_ascii=False)+"\n").encode())
    print(report)
