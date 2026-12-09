"""Rebuild the two raster indices and find the exact training/test collision. No packages required."""
from collections import Counter,defaultdict
from hashlib import sha256
from itertools import combinations,product
import json
from pathlib import Path

LAB=Path(__file__).resolve().parent
FOLDERS={"v1":"b-data-first-v1","v2":"b-data-family-v2"}
INDEX={"v1":"5e2e045d2dab0a973d1b9bf10077cc45a8fcbdd248a76a0154591b10dec3f72d",
       "v2":"66f163d446726dda044903e12d61cea4da68f770c05a6252c9f1ea1a9101e1bd"}
COLORS={"teal":bytes([32,160,128]),"orange":bytes([224,96,32])}
SPLITS=("train","validation","test","test_speed_ood")
EXAMPLE=("x32_y16_orange_left_s1","x24_y16_orange_right_s1")


def digest(raw):
    return sha256(raw).hexdigest()


def frame(x,y,color):
    if not (0<=x<=56 and 0<=y<=56):
        raise ValueError("Square outside canvas")
    bg=bytes([16,16,16])
    stripe=COLORS[color]*8
    blank=bg*64
    def line(center):
        return bg*x+center+bg*(56-x)
    return blank*y+line(bytes(6)+stripe[6:])*2+line(stripe)*6+blank*(56-y)


def groups(version):
    def key(item):
        return digest(f"lab112-b-{version}|{item}".encode()),item
    gids=[f"x{x:02}_y{y:02}_{c}" for x,y,c in product(range(24,33,2),range(8,49,8),COLORS)]
    if version=="v1":
        order=sorted(gids,key=key)
        return {g:"train" if i<40 else "validation" if i<50 else "test" for i,g in enumerate(order)}
    fam={}
    for color in COLORS:
        for i,f in enumerate(sorted({g[4:] for g in gids if g.endswith(color)},key=key)):
            fam[f]="train" if i<4 else "validation" if i==4 else "test"
    return {g:fam[g[4:]] for g in gids}


def audit(version):
    raw=(LAB/"results"/FOLDERS[version]/"clips.jsonl").read_bytes()
    if digest(raw)!=INDEX[version]:
        raise ValueError("Unexpected index bytes")
    rows=[json.loads(line) for line in raw.splitlines()]
    counts=Counter(r["split"] for r in rows)
    assert counts==dict(zip(SPLITS,[160,40,40,20])) and len({r["id"] for r in rows})==260
    assigned=groups(version)
    observed=defaultdict(set)
    all_frames=defaultdict(set)
    firsts=defaultdict(set)
    family=defaultdict(set)
    for r in rows:
        x,y=r["positions"][0]
        color=r["color"]
        d,s=r["condition"]
        assert (d,s)==(r["direction"],r["speed_pixels_per_frame"])
        group=f"x{x:02}_y{y:02}_{color}"
        assert group==r["group_id"] and group[4:]==r.get("family_id",group[4:])
        assert r["id"]==group+("_left" if d==-1 else "_right")+f"_s{s}"
        split=r["split"]
        assert assigned[group]==("test" if split=="test_speed_ood" else split)
        assert (s==3)==(split=="test_speed_ood")
        assert r["shape"]==[9,64,64,3] and r["timestamps"]==[j*.25 for j in range(9)]
        expected=[[x+d*s*j,y] for j in range(9)]
        assert expected==r["positions"]
        frames=[frame(a,b,color) for a,b in expected]
        hashes=list(map(digest,frames))
        assert r["first_frame_sha256"]==hashes[0] and r["frame_sha256"]==hashes
        assert r["clip_rgb_sha256"]==digest(b"".join(frames))
        observed[group].add((d,s))
        all_frames[split].update(hashes)
        firsts[split].add(hashes[0])
        family[split].add(group[4:])
    for g,sp in assigned.items():
        assert observed[g]==set(product((-1,1),(1,2,3) if sp=="test" else (1,2)))
    intersections={}
    for a,b in combinations(SPLITS,2):
        intersections[a+"__"+b]=dict(first=len(firsts[a]&firsts[b]),all_frames=len(all_frames[a]&all_frames[b]),
                                     families=len(family[a]&family[b]))
    example=[]
    for name in EXAMPLE:
        r,=[r for r in rows if r["id"]==name]
        example.append({k:r[k] for k in ("id","split","positions","frame_sha256")})
    shared=[(i,j) for i,u in enumerate(example[0]["frame_sha256"]) for j,v in enumerate(example[1]["frame_sha256"]) if u==v]
    assert shared==[(i,8-i) for i in range(9)]
    assert intersections["train__test"]["first"]==0
    if version=="v1":
        assert [r["split"] for r in example]==["train","test"]
        assert intersections["train__test"]["all_frames"]==173
    else:
        assert example[0]["split"]==example[1]["split"]
        assert all(not obj["all_frames"] for k,obj in intersections.items() if k!="test__test_speed_ood")
    rotations={}
    if version=="v2":
        for sp in SPLITS[1:]:
            cond=[r["condition"] for r in rows if r["split"]==sp]
            pairs=list(zip(cond,cond[1:]+cond[:1]))
            rotations[sp]=dict(total=len(pairs),direction_change=sum(a[0]!=b[0] for a,b in pairs),
                               speed_change=sum(a[1]!=b[1] for a,b in pairs))
    return dict(index=INDEX[version],rows=len(rows),frame_slots=len(rows)*9,intersections=intersections,
                example=example,same_pixels=shared,rotations=rotations)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Use Python without -O")
    print(json.dumps({k:audit(k) for k in FOLDERS},indent=2))
