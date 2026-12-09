"""Recheck the five remaining translations and the eight-bit practice problem."""
from itertools import product
from easy_vibe_locales import verify,save


def inspect(lines,rows,widgets,fences):
    assert len(rows)==175 and len(widgets)==12 and not fences
    assert [sum(t.startswith(k) for i,t in rows) for k in ("## ","### ","|")]==[7,10,19]
    return dict(decimal_example=[i for i,t in rows if "9 + 2 = 11" in t])


def half(a,b):
    return a^b,a&b


def full(a,b,carry):
    x,c1=half(a,b)
    y,c2=half(x,carry)
    return y,c1|c2


def ripple(a,b,bits):
    value=carry=0
    for i in range(bits):
        into=carry
        low,carry=full((a>>i)&1,(b>>i)&1,carry)
        value|=low<<i
    return value,carry,into^carry


def signed(byte):
    return byte if byte<128 else byte-256


def exercise():
    for a,b in product(range(2),repeat=2):
        assert half(a,b)==((a+b)%2,(a+b)//2)
        for c in range(2):
            assert full(a,b,c)==((a+b+c)%2,(a+b+c)//2)
    counts=[[0,0],[0,0]]
    for a,b in product(range(256),repeat=2):
        word,out,overflow=ripple(a,b,8)
        assert word+256*out==a+b
        exact=signed(a)+signed(b)
        assert overflow==int(exact < -128 or exact > 127)
        counts[out][overflow]+=1
    assert sum(map(sum,counts))==65536
    examples=[]
    for a,b in [(19,22),(255,1),(127,1),(128,255),(121,22)]:
        word,out,overflow=ripple(a,b,8)
        examples.append(dict(inputs=[a,b],unsigned_total=a+b,signed_total=signed(a)+signed(b),
                             signed_low_byte=signed(word),carry=out,signed_overflow=overflow))
    return dict(half=4,full=8,byte_pairs=65536,carry_by_signed_overflow=counts,examples=examples)


if __name__=="__main__":
    assert __debug__
    result=verify(__file__,"easy-vibe-root-10.jsonl",2,"appendix/1-computer-fundamentals/transistor-to-cpu.md",
                  ["en","de-de","fr-fr","ja-jp","ko-kr"],inspect)
    assert all(len(e["decimal_example"])==1 for e in result["editions"].values())
    result.update(exercise=exercise(),scope="非空行去首尾空白后顺序映射。另以自写布尔逻辑模拟八位加法，不代表上游演示执行、晶体管测量或芯片规格核查。")
    save(__file__,result)
