"""Recheck the unchanged progress controls and the reader's display preferences independently."""
import importlib
from pathlib import Path
import sys
from part17_reader_zip import HERE, read, write, digest


def check(cli):
    driver = importlib.import_module("part13-progress")
    result = dict(commit=read(HERE / "reading-position-build.json")["commit"],
                  driver=digest(Path(driver.__file__)),
                  scope="本地 Chromium。进度拖动、回顶和菜单沿用前一批操作。另起会话操作同一浏览器的阅读设置，再写入两条测试记录核对旧格式及异常字段回退。")
    for key, script in (("progress", driver.JS), ("preferences", HERE / "reading-position-preferences.js")):
        driver.JS = script
        result[key] = dict(script=digest(script), **driver.browser(cli))
        print(key, result[key]["checks"], flush=True)
    return result


if __name__ == "__main__":
    assert __debug__
    write(Path(__file__).with_suffix(".json"), check(sys.argv[1]))
