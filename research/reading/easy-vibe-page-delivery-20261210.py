"""Run the two small button examples together and distinguish an index page from a directory listing."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import build_opener, ProxyHandler
import json
import re
import sys

pm = import_module("easy-vibe-stage3-controls-20261210")
structure = import_module("easy-vibe-spec-variants-20261210").structure
sys.path.insert(0, str(pm.ROOT / "research/first-edition-review"))
browser = import_module("kimi-sparse").exercise
LOCALES = ["zh-cn","ar-sa","de-de","en","es-es","fr-fr","ja-jp","ko-kr","vi-vn","zh-tw"]
ARTICLE = "stage-1/appendix-articles/example0-2/vibe-coding-tools-build-website-with-ai-coding-and-design-agents.md"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def fixture(root, language):
    path = f"docs/{language}/{ARTICLE}"
    lines = pm.checked_text(path)
    snippets = ["\n".join(lines[lo:hi-1]) for lo,hi,_ in structure(lines)["fences"]]
    function, = [s for s in snippets if "alert(" in s]
    markup, = [s for s in snippets if "onclick=" in s]
    message = re.fullmatch(r'\s*function showAlert\(\)\s*\{\s*alert\("([^"<>]+)"\);?\s*\}\s*',function)[1]
    label = re.fullmatch(r'\s*<button onclick="showAlert\(\)">([^<>]+)</button>\s*',markup)[1]
    root.mkdir(parents=True)
    (root / "index.html").write_text('<!doctype html><meta charset="utf-8"><main data-sample="button">'+markup+
                              '</main><script src="./app.js"></script>',encoding="utf8")
    (root / "app.js").write_text(function,encoding="utf8")
    return dict(locale=language, label=label, message=message, source=pm.INDEX[path]["blob_sha"])


def check(cli):
    with TemporaryDirectory() as temp:
        root = Path(temp)
        cases = [fixture(root / "pages" / lang,lang) for lang in LOCALES]
        fixture(root / "nested" / "dist","en")
        handler = partial(Quiet,directory=str(root))
        with ThreadingHTTPServer(("127.0.0.1",0), handler) as server:
            thread = Thread(target=server.serve_forever,daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{server.server_port}"
            try:
                network = build_opener(ProxyHandler({}))
                statuses = []
                for url, expected_marker in [("/pages/en/",True),("/nested/",False),("/nested/dist/",True)]:
                    with network.open(base+url,timeout=10) as response:
                        data=response.read()
                        assert response.status==200 and (b'data-sample="button"' in data)==expected_marker
                        listing=b'href="dist/"' in data
                        assert listing == (url=="/nested/")
                        statuses.append(dict(path=url,status=response.status,page_marker=expected_marker,lists_dist=listing))
                template = Path(__file__).with_suffix(".js").read_text("utf8")
                script = root / "browser.js"
                script.write_text(template.replace("__ADDRESS__", json.dumps(base)).replace("__CASES__",json.dumps(cases)),encoding="utf8")
                result = browser(cli,script)
            finally:
                server.shutdown()
                thread.join()
    assert result["runs"]==cases and not result["errors"]
    return dict(commit=pm.MANIFEST["commit"], browser=result, local_responses=statuses,
                scope="仅在回环地址加载两段固定示例并点击；嵌套目录使用 Python 标准库的目录列表行为。未上传或访问托管服务。")


if __name__=="__main__":
    assert __debug__
    print(json.dumps(check(sys.argv[1]),ensure_ascii=False,indent=2))
