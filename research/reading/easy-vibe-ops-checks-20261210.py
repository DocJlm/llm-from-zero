"""Static source comparisons and a counterexample using real ZIP sizes, without live services."""
from hashlib import sha256
import json
from pathlib import Path
from easy_vibe_ops_review import ROOT, SPECS, ledger, source


def same_code(topic, indices):
    rows = [json.loads(line) for line in ledger(topic).read_text('utf8').splitlines()]
    result = []
    for i in indices:
        def compare(lang, reviewed):
            file,_,_,layout = source(topic,lang)
            a,b,tag = layout["fences"][i]
            payload = (ROOT/".references/datawhalechina/easy-vibe"/file["path"]).read_text("utf8").splitlines()
            # Only these example blocks: # starts a comment in the checked lines.
            selected = {n:payload[n-1].partition("#")[0].rstrip() for n in range(a+1,b)}
            actual = {n:t for n,t in selected.items() if t}
            assert actual and (reviewed is None or set(actual)<=set(reviewed))
            return tag, list(actual), list(actual.values())
        tag, pos, canonical = compare("zh-cn",None)
        lines = {}
        for lang,note in zip(SPECS[topic][2],rows,strict=True):
            label, ids, code = compare(lang,note["reviewed_nonempty"])
            assert code==canonical and label==tag
            lines[lang] = ids
        result.append(dict(label=tag,cn=pos,targets=lines,
                           sha256=sha256("\n".join(canonical).encode()).hexdigest()))
    return result


def cache():
    archive = ROOT/"research/reader-archive-audit-v1/production-downloads.json"
    packages = read(archive)["files"]
    files = []
    for name in ("math-ml-v1.zip","application-retrieval.zip"):
        record, = [r for r in packages if r["path"].endswith("/"+name)]
        data = (ROOT/"docs/public"/record["path"]).read_bytes()
        assert len(data)==record["bytes"] and sha256(data).hexdigest()==record["sha256"]
        files.append({k:record[k] for k in ("path","bytes","sha256")})
    # One request per file. Hit returns that whole file, miss fetches it once.
    total = sum(r["bytes"] for r in files)
    results = []
    for hit,miss in ((0,1),(1,0)):
        served = files[hit]["bytes"]
        origin = files[miss]["bytes"]
        assert total-origin==served and 2*served!=total
        results.append(dict(hit=files[hit]["path"],request_hit_percent=50,origin_bytes=origin,
                            byte_hit_percent=100*served/total))
    rate=1_000_000*3600//8
    return dict(files=files,egress=total,scenarios=results,bytes_in_hour=rate,
                MB=rate/1_000_000,MiB=rate/2**20)


def read(path):
    return json.loads(path.read_bytes())


if __name__=="__main__":
    assert __debug__
    checks = {"ci-cd":[12],"cloud-iam":[12,13,14,15],"docker-containers":[1,2],"kubernetes":[2,3]}
    output = dict(runner=sha256(Path(__file__).read_bytes()).hexdigest(),
                  fences={topic:same_code(topic,ids) for topic,ids in checks.items()},
                  arithmetic=cache(),
                  scope="仅对指定围栏去掉井号后的文字、行尾空白及空行，保留前导缩进比较。未执行上游代码。两个 ZIP 的字节数取自现有文件，命中安排为构造情形，未测 CDN、费用或网络速度。")
    print(output["arithmetic"])
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(output,ensure_ascii=False,indent=2)+"\n").encode())
