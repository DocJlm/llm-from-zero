"""Read the delivered EMA example on phone and desktop and verify its actual download."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np

ROOT = Path.cwd()
HERE = ROOT / "research/first-edition-review"
SCRATCH = ROOT / ".references/part16-denoiser-review"
ENTRY = "http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/latent-image-generation"
NAME = "conditional-denoiser-recovery.zip"


def check(cli):
    SCRATCH.mkdir(parents=True, exist_ok=True)
    commands = ["node", cli, "-s=denoiser-recovery-review"]
    js = """async page => {
      const results = [], errors = [];
      page.on('pageerror', e => errors.push(e.message));
      for (const width of [390,1280]) {
        await page.setViewportSize({width,height:850});
        await page.goto(ENTRY);
        const link = page.getByRole('link',{name:'下载四路去噪恢复实验',exact:true});
        await link.scrollIntoViewIfNeeded();
        const table = page.getByRole('table').filter({has:page.getByRole('columnheader',{name:'去噪输入',exact:true})});
        const rows = await table.locator('tbody tr').evaluateAll(rs=>rs.map(r=>Array.from(r.cells,c=>c.innerText)));
        const text = await page.locator('p').filter({hasText:'取像素路线的第一张固定探针图'}).innerText();
        const formula = await page.locator('annotation[encoding="application/x-tex"]').allTextContents();
        if(!formula.some(x=>x.includes('m_8=0.999m_7+0.001w_8')))throw Error('missing EMA formula');
        if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('horizontal overflow');
        if(width===390) {
          const [download] = await Promise.all([page.waitForEvent('download'),link.click()]);
          await download.saveAs(DOWNLOAD);
        }
        results.push({width,rows,text});
        await page.locator('.pager-link.next').click();
        await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1614);
      }
      return {results,errors};
    }""".replace("ENTRY", json.dumps(ENTRY)).replace("DOWNLOAD", json.dumps((SCRATCH / NAME).as_posix()))
    try:
        subprocess.run([*commands, "open", ENTRY], capture_output=True, check=True, timeout=120)
        run = subprocess.run([*commands, "run-code", js], capture_output=True, timeout=240)
        stdout = run.stdout.decode("utf8", "replace").replace("\r\n", "\n")
        if run.returncode or "### Error" in stdout or "### Result\n" not in stdout:
            raise RuntimeError(stdout[-3600:])
        browser = json.JSONDecoder().raw_decode(stdout.split("### Result\n", 1)[1].lstrip())[0]
        assert not browser["errors"]
        expected = []
        for route, label in (("PIX", "原图像素"), ("AE", "普通 AE 连续编码"), ("KL", "KL 后验表示"), ("VQ", "VQ 量化前编码")):
            p = HERE / "part16-conditional-diffusion/recovery" / f"R-{route}-diff/ema-step8.npz"
            with np.load(p) as a:
                delta = np.abs(a["ema"].astype(np.float64) - a["reset_ema"])
                expected.append([label, f"{delta.size:,}", f"{delta.max():.6f}"])
                if route == "PIX":
                    values = [f"{float(a[k][0,0,0,0]):.6f}".replace("-", "−") for k in ("raw", "ema", "reset_ema")]
        assert [r["width"] for r in browser["results"]] == [390, 1280]
        for entry in browser["results"]:
            assert entry["rows"] == expected and all(v in entry["text"] for v in values), entry
        sha = hashlib.sha256((SCRATCH / NAME).read_bytes()).hexdigest()
        assert sha == json.loads((HERE / "part16-denoiser-bundle.json").read_bytes())["sha256"]
        result = dict(widths=[390, 1280], table_rows=expected, pixel_example=values, next_order=1614, errors=[], download_sha256=sha)
        (HERE / "part16-denoiser-browser.json").write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode())
        print(result)
    finally:
        subprocess.run([*commands, "close"], capture_output=True, timeout=45)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli")
    check(parser.parse_args().cli)
