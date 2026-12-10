"""Exercise the image helpers and the result node from the pinned tutorials, without a model."""
import ast
import base64
from hashlib import sha256
from importlib import import_module
import io
import json
from typing import Optional
from PIL import Image, __version__ as pillow_version

pm = import_module("easy-vibe-stage3-controls-20261210")
locales = ["zh-cn","ar-sa","de-de","en","es-es","fr-fr","ja-jp","ko-kr","vi-vn","zh-tw"]


def function(lines,name):
    i, = [n for n,s in enumerate(lines) if s.startswith("def "+name+"(")]
    j = i+1
    while j<len(lines) and (not lines[j].strip() or lines[j].startswith(" ")):
        j+=1
    block = "\n".join(lines[i:j]).rstrip()
    node, = ast.parse(block).body
    assert isinstance(node,ast.FunctionDef) and node.name==name and not node.decorator_list
    return block,dict(lines=[i+1,i+len(block.splitlines())],sha256=sha256(block.encode()).hexdigest())


def check():
    original=Image.new("RGBA",(2,3))
    original.putdata([(39,57,75,a) for a in (0,17,64,128,200,255)])
    records=[]
    for locale in locales:
        paths = [f"docs/{locale}/stage-2/frontend/{slug}/index.md" for slug in ("lovart-assets","hogwarts-portraits")]
        images,portrait = map(pm.checked_text,paths)
        env=dict(Image=Image,Optional=Optional,io=io,base64=base64)
        evidence={}
        for name,lines in [("image_to_base64_data_uri",images),("base64_to_image",images),("main",portrait)]:
            block, evidence[name]=function(lines,name)
            exec(compile(block,"<fixed teaching function>","exec"),env)
        uri=env["image_to_base64_data_uri"](original)
        prefix,data=uri.split(",",1)
        assert prefix=="data:image/png;base64"
        decoded=env["base64_to_image"](data)
        assert decoded.format=="PNG" and decoded.size==original.size and decoded.mode=="RGBA"
        assert decoded.tobytes()==original.tobytes()
        values=[0,1,5,10,"5",99]
        saved=[env["main"]("示例文本","示例标记",v)["result"] for v in values]
        assert [v["elon_score"] for v in saved]==values and all(v["elon_chat"]=="示例文本" and v["elon_x"]=="示例标记" for v in saved)
        records.append(dict(locale=locale,source_blobs=[pm.INDEX[p]["blob_sha"] for p in paths],functions=evidence,
                            decoded_size=decoded.size,mode=decoded.mode,rgba_sha256=sha256(decoded.tobytes()).hexdigest(),
                            alpha=list(decoded.getchannel("A").getdata()),returned_scores=[v["elon_score"] for v in saved]))
    return dict(commit=pm.MANIFEST["commit"],pillow=pillow_version,records=records,
                scope="自制的六个像素和固定字段。只执行三个已定位的固定函数；无网络请求、模型调用或真实人物评价。")


if __name__=="__main__":
    assert __debug__
    print(json.dumps(check(),ensure_ascii=False,indent=2))
