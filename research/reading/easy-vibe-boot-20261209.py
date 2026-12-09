"""Check the common five-stage version and contrast three local HTTP request targets."""
from pathlib import Path
from hashlib import sha1,sha256
from http.server import BaseHTTPRequestHandler,HTTPServer
from threading import Thread
from urllib.request import build_opener,ProxyHandler
import json
import re

ROOT=Path(__file__).resolve().parents[2]
FILES=ROOT/".references/datawhalechina/easy-vibe"
MANIFEST=json.loads((ROOT/"research/manifests/datawhalechina--easy-vibe.json").read_bytes())
LOOKUP={r["path"]:r for r in MANIFEST["files"]}


def summary(path):
    data=(FILES/path).read_bytes()
    digest=sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
    assert digest==LOOKUP[path]["blob_sha"]
    lines=data.decode("utf8").splitlines()
    def find(text):
        return [n for n,s in enumerate(lines,1) if text in s]
    return dict(path=path,blob=digest,lines=len(lines),sections=[i for i,s in enumerate(lines,1) if s.startswith("## ")],
                fourth_level=find("#### "),widgets=[s for s in lines if re.fullmatch(r"<\w+\s*/>",s)],
                bare=find("`https://www.example.com`"),request=find("GET /index.html HTTP/1.1"),
                dns_example=find("93.184.216.34"),length=find("Content-Length: 1234"))


def probe():
    seen=[]
    class Echo(BaseHTTPRequestHandler):
        protocol_version="HTTP/1.1"
        def log_message(self,*unused):
            pass
        def do_GET(self):
            content="同一页".encode("utf8")
            seen.append([self.command,self.path,self.request_version])
            self.send_response(200)
            self.send_header("Content-Type","text/plain; charset=utf-8")
            self.send_header("Content-Length",str(len(content)))
            self.send_header("Connection","close")
            self.end_headers()
            self.wfile.write(content)
    hashes=[]
    with HTTPServer(("127.0.0.1",0),Echo) as server:
        opener=build_opener(ProxyHandler({}))
        worker=Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            for target in ("","/index.html","/path/to/page?query=1#local"):
                with opener.open("http://127.0.0.1:"+str(server.server_port)+target,timeout=4) as response:
                    data=response.read()
                    assert response.status==200 and int(response.headers["Content-Length"])==len(data)==9
                    hashes.append(sha256(data).hexdigest())
        finally:
            server.shutdown()
            worker.join(timeout=5)
            assert not worker.is_alive()
    assert seen==[["GET",s,"HTTP/1.1"] for s in ["/","/index.html","/path/to/page?query=1"]]
    assert len(set(hashes))==1
    return dict(requests=seen,same_body=hashes[0],body_bytes=9)


def audit():
    records=[json.loads(s) for s in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines()]
    exemplar=records[0]
    assert exemplar["status"]=="full_text_read" and "/en/" in exemplar["path"]
    rows=[]
    for n,item in enumerate(records):
        row=summary(item["path"])
        assert item["commit"]==MANIFEST["commit"] and row["blob"]==item["blob_sha"]
        assert len(row["sections"])==len(row["fourth_level"])==len(row["widgets"])==7
        assert row["bare"] and row["request"] and row["length"] and row["dns_example"]
        if n:
            assert row["widgets"]==rows[0]["widgets"] and item["status"]=="duplicate"
            assert item["canonical_path"]==exemplar["path"] and item["canonical_blob_sha"]==exemplar["blob_sha"]
        rows.append(row)
    chinese=summary(exemplar["parallel_path"])
    assert len(rows)==8 and chinese["lines"]==868 and chinese["widgets"]!=rows[0]["widgets"]
    return dict(commit=MANIFEST["commit"],five_stage=rows,other_version=chinese,
                scope="八份 Markdown 文字按相同五阶段讲解顺序、组件与示意报文对齐。简中另有十五步。仅实测标准库客户端与回环服务器，未运行上游组件或测试真实引导、DNS、HTTPS。",
                local=probe(),references=["https://uefi.org/specs/UEFI/2.10/03_Boot_Manager.html","https://www.rfc-editor.org/rfc/rfc9112.html","https://www.rfc-editor.org/rfc/rfc9114.html","https://www.rfc-editor.org/rfc/rfc9110.html"],
                checks=["UEFI 2.10 第 3 章 BootOrder 和启动项，不能一概解释为读取磁盘首扇区。",
                        "RFC 9112 第 3.2.1 节，普通直连 GET 空路径用 /，服务端可以映射到同一份内容。",
                        "RFC 9114 说明 HTTP/3 使用 QUIC。TCP 三次握手的时序限于特定连接。",
                        "RFC 9110 第 9.3.4 节，PUT 请求按给出的表示创建或替换目标资源的状态。"])


if __name__=="__main__":
    assert __debug__
    report=audit()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(report["local"],len(report["five_stage"]))
