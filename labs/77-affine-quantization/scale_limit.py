"""Compare a binary16 multiplier with binary32 and Lab77's exact fractional step."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
from runpy import run_path
from struct import pack, unpack

LAB=run_path(str(Path(__file__).with_name("affine_quantization.py")))


def cast(value, fmt):
    # Explicitly model round-to-nearest overflow as signed infinity.
    try:
        return unpack("<"+fmt, pack("<"+fmt, value))[0]
    except OverflowError:
        return math.copysign(math.inf,value)


def quantize(values, fmt):
    multiplier=cast(127/max(map(abs,values)),fmt)
    codes=[]
    for v in values:
        scaled=cast(v*multiplier,fmt)
        # All three inputs are nonzero. Either clamp an infinity or round a finite value.
        code = max(-128,min(127,round(scaled))) if math.isfinite(scaled) else (127 if scaled>0 else -128)
        codes.append(code)
    return dict(multiplier=multiplier if math.isfinite(multiplier) else "inf",
                codes=codes,decoded=[cast(c/multiplier,"f") for c in codes])


def evaluate(power):
    if power not in (8,9,10,11):
        raise ValueError("Choose an exponent from 8 to 11.")
    values=[cast(v*2.0**-power,"e") for v in [1, .25, -.5]]
    step=Fraction(1,127*2**power)
    exact=[LAB["encode"](Fraction(x),step,0,-128,127) for x in values]
    half=quantize(values,"e")
    single=quantize(values,"f")
    assert single["codes"] == exact
    assert [cast(float(LAB["decode"](c,step,0)),"f") for c in exact] == single["decoded"]
    return dict(power=power,values=values,step=str(step),exact=exact,binary16=half,binary32=single)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--power", type=int, choices=range(8,12), default=10)
    print(json.dumps(evaluate(p.parse_args().power),indent=2,allow_nan=False))
