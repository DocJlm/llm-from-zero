"""Finite counterexamples on invented JSON, no checkpoint input."""
from importlib import import_module
from pathlib import Path
from part17_reader_zip import write
check=import_module("music3-model-inventory").check_header

def pack(text):
    data=text.encode()
    return len(data).to_bytes(8,"little")+data

x='{"dtype":"F32","shape":[],"data_offsets":[0,4]}'
y='{"dtype":"BF16","shape":[3],"data_offsets":[4,10]}'
normal='{"x":'+x+',"y":'+y+'}'


if __name__=="__main__":
    assert __debug__
    header=pack(normal)
    assert len(check(header,len(header)+10))==2
    cases={"prefix":(header[:7]+b"\x01"+header[8:],10),
           "truncated_header":(header[:-1],10),
           "shape":(pack(normal.replace("[3]","[4]")),10),
           "negative":(pack(normal.replace("[3]","[-1]")),10),
           "dtype":(pack(normal.replace("F32","ABC")),10),
           "duplicate_name":(pack(normal.replace('"y"','"x"')),10),
           "overlap":(pack(normal.replace("[4,10]","[3,9]")),9),
           "gap":(pack(normal.replace("[4,10]","[5,11]")),11),
           "truncated_payload_size":(header,9)}
    failures={}
    for key,(raw,size) in cases.items():
        try:
            check(raw,len(raw)+size)
        except (ValueError,AssertionError) as e:
            failures[key]=type(e).__name__
        else:
            raise AssertionError(key)
    write(Path(__file__).with_suffix(".json"),dict(valid_scalar_and_vector=True,rejected=failures,
          scope="固定九个文件使用的 BF16 与 F32 子集。仅检查文件头和报告长度，不验证数值或完整格式标准。"))
    print(failures)
