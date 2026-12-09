"""Run the measured tables through Playwright CLI and verify the actual browser ZIP."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import HERE, ROOT, read, write

if __name__ == "__main__":
    assert __debug__
    runner = import_module("pythia-steps-reader")
    runner.WORK = ROOT/".references/smollm-headers-20261209"
    runner.INTRO.TEMP = runner.WORK
    runner.JS = Path(__file__).with_suffix(".js")
    runner.SHOTS = ROOT/"output/playwright/smollm-headers"
    runner.SHOTS.mkdir(exist_ok=True,parents=True)
    runs = [runner.browser(sys.argv[1],w,t) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]]
    for run in runs:
        assert len(run["measurements"])==6
        for i in (0,2,4):
            normal,large = run["measurements"][i:i+2]
            assert float(normal["cellFont"][:-2]) < float(large["cellFont"][:-2]), (normal,large)
    write(runner.JS.with_suffix(".json"),dict(build=read(HERE/"smollm-headers-build.json")["commit"],
          viewport_height=900,capture_height=1400,runs=runs))
