"""Match fixed zh-tw editions to previously read zh-cn files without treating text changes as glyphs."""
from collections import Counter
from hashlib import sha1,sha256
import json
from pathlib import Path
from easy_vibe_locales import ROOT,HERE,save

# Project-local allowlist inspected for these comparisons only. No fuzzy alignment.
PAIRS=(
    "发發 务務 语語 应應 开開 编編 数數 时時 后後 动動 业業 据據 态態 计計 处處 优優 "
    "网網 码碼 与與 选選 实實 点點 学學 适適 内內 为為 运運 类類 设設 场場 进進 单單 "
    "现現 关關 调調 说說 习習 对對 协協 库庫 这這 术術 构構 电電 体體 错錯 区區 链鏈 "
    "络絡 辑輯 间間 机機 长長 强強 逻邏 响響 过過 结結 标標 试試 证證 块塊 释釋 备備 "
    "从從 让讓 较較 检檢 边邊 维維 参參 门門 问問 创創 转轉 风風 监監 导導 变變 传傳 "
    "种種 准準 轻輕 环環 测測 历歷 迁遷 来來 会會 规規 经經 层層 储儲 缓緩 请請 节節 "
    "稳穩 键鍵 迟遲 复複 银銀 难難 载載 险險 执執 档檔 联聯 记記 别別 杂雜 丰豐 驱驅 "
    "远遠 扩擴 锁鎖 权權 销銷 护護 拟擬 续續 随隨 车車 里裡 杀殺 识識 阶階 录錄 势勢 "
    "严嚴 读讀 达達 离離 争爭 仓倉 义義 页頁 该該 详詳 两兩 赖賴 决決 养養 旧舊 总總 "
    "办辦 买買 临臨 还還 钟鐘 针針 购購 轮輪 馈饋 显顯 亿億 产產 专專 跃躍 头頭 战戰 "
    "评評 连連 组組 飞飛 书書 软軟 论論 鲜鮮 黄黃 马馬 获獲 损損 东東 双雙 齐齊 乱亂 "
    "签簽 隐隱 栈棧 径徑 败敗 龄齡 顾顧 费費 闻聞 邮郵 乐樂 鉴鑑 状狀 营營 认認 输輸 "
).split()
assert len(PAIRS)==len({t for s,t in PAIRS})==192
MAPPING=str.maketrans({t:s for s,t in PAIRS})
BASE="appendix/4-server-and-backend/"
CASES=[("backend-languages",49,1),("cross-platform",18,3),("message-queues",38,1)]


def classify(a,b):
    """Map only equal positions. Read changed fenced lines including comments independently."""
    assert len(a)==len(b)
    groups={}
    inside=False
    for i,(s,t) in enumerate(zip(a,b,strict=True),1):
        if s.strip().startswith(chr(96)*3):
            assert s==t
            inside=not inside
        if not s.strip() and not t.strip():
            label="blank" if s==t else "blank_changed"
        elif s==t:
            label="same"
        elif t.translate(MAPPING)!=s:
            label="different_read"
        elif inside:
            label="fence_variant_read"
        else:
            label="glyph"
        groups[i]=label
    assert not inside
    return groups


def analyze():
    m=json.loads((ROOT/"research/manifests/datawhalechina--easy-vibe.json").read_bytes())
    docs={r["path"]:r for r in m["files"]}
    def verified(path):
        body=(ROOT/".references/datawhalechina/easy-vibe"/path).read_bytes()
        assert len(body)==docs[path]["bytes"] and sha256(body).hexdigest()==docs[path]["sha256"]
        assert sha1(b"blob "+str(len(body)).encode()+b"\0"+body).hexdigest()==docs[path]["blob_sha"]
        return body.decode("utf8").splitlines()

    result={}
    for name,number,at in CASES:
        original=HERE/f"easy-vibe-root-{number}.jsonl"
        note=json.loads(original.read_text("utf-8-sig").splitlines()[at-1])
        cn="docs/zh-cn/"+BASE+name+".md"
        tw=cn.replace("/zh-cn/","/zh-tw/")
        assert note["path"]==cn and note["status"]=="full_text_read" and note["read_scope"]
        assert all(note[k]==m[k] for k in ("repository","commit"))
        a,b=verified(cn),verified(tw)
        if name=="cross-platform":
            groups={i:("full_read" if t.strip() else "blank") for i,t in enumerate(b,1)}
        else:
            groups=classify(a,b)
        counts=dict(Counter(groups.values()))
        read=[i for i,kind in groups.items() if kind.endswith("_read")]
        assert all(b[i-1].strip() for i in read)
        assert len(read)+counts.get("same",0)+counts.get("glyph",0)==sum(bool(t.strip()) for t in b)
        if name=="backend-languages":
            assert [n for n,k in groups.items() if k=="different_read"]==[8,41,155,194,648,672,684,695]
            assert "可見性範圍" in b[193] and "垃圾回收" in b[199]
        if name=="message-queues":
            assert "10万/s" in b[317] and "1000/s" in b[318] and "99,000" in b[326]
        result[name]=dict(path=tw,canonical_path=cn,canonical_reading=original.relative_to(ROOT).as_posix()+f"#L{at}",
                          bytes=docs[tw]["bytes"],sha256=docs[tw]["sha256"],blob_sha=docs[tw]["blob_sha"],
                          canonical_blob_sha=docs[cn]["blob_sha"],last=len(b),counts=counts,read=read,
                          glyph_lines=[i for i,k in groups.items() if k=="glyph"])
    return m,result


if __name__=="__main__":
    assert __debug__
    manifest,editions=analyze()
    path=Path(__file__).with_suffix(".jsonl")
    notes=[json.loads(s) for s in path.read_text("utf8").splitlines()]
    for note,item in zip(notes,editions.values(),strict=True):
        assert all(note[k]==manifest[k] for k in ("repository","commit"))
        assert all(note[k]==item[k] for k in ("path","canonical_path","canonical_reading","bytes","blob_sha","canonical_blob_sha"))
        assert note["status"]=="duplicate" and note["type"]=="localized_translation"
        assert note["observation"] and note["observation_lines"] and note["read_lines"]==item["read"]
        assert note["line_counts"]==item["counts"] and note["verification"]==path.with_suffix(".json").relative_to(ROOT).as_posix()
        b=(ROOT/".references/datawhalechina/easy-vibe"/item["path"]).read_text("utf8").splitlines()
        assert all(b[i-1].strip() for i in note["observation_lines"])
    # Discrete counts for the three possible admission rates with a single one-second burst.
    rows=[]
    for accepted in (100000,10000,5000):
        left=accepted
        queue=[]
        while left:
            left-=min(1000,left)
            queue.append(left)
        assert queue[0]==accepted-1000 and len(queue)*1000==accepted
        rows.append(dict(accepted=accepted,after_one_second=queue[0],extra_seconds=len(queue)-1,total_seconds=len(queue)))
    save(__file__,dict(commit=manifest["commit"],notes_sha256=sha256(path.read_bytes()).hexdigest(),
                       editions=editions,glyph_pairs=len(PAIRS),burst=rows,
                       scope="后端语言与消息队列仅依同一行号映射。跨平台另读全部非空行。余量为三种互斥假设下的算术，无服务或压力测试。"))
