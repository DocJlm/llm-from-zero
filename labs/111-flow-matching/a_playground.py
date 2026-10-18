"""Lab111 learner playground: standard-library calculations, never model training."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys


def finite_value(text):
    value=float(text)
    if not math.isfinite(value) or abs(value)>1_000_000:
        raise argparse.ArgumentTypeError("请输入有限数，绝对值不超过1000000")
    return value


def plus(x,y,scale=1.): return [a+scale*b for a,b in zip(x,y)]
def difference(x,y): return [a-b for a,b in zip(x,y)]
def norm(x): return math.hypot(*x)


def schedule(path,t):
    if path=="linear": return t,1-t,1.,-1.
    a,s=math.sin(math.pi*t/2),math.cos(math.pi*t/2)
    if t==0: a,s=0.,1.
    if t==1: a,s=1.,0.
    return a,s,math.pi*s/2,-math.pi*a/2


def pair(args):
    if len(args.noise)!=len(args.target) or not 1<=len(args.noise)<=32:
        raise ValueError("noise与target需要相同长度，且每个数组有1至32个数")
    if not 0<=args.time<=1 or args.dt<0 or args.time+args.dt>1:
        raise ValueError("time与time+dt均须在[0,1]内，dt不能为负")
    a,s,da,ds=schedule(args.path,args.time)
    current=[a*y+s*n for n,y in zip(args.noise,args.target)]
    velocity=[da*y+ds*n for n,y in zip(args.noise,args.target)]
    advanced=plus(current,velocity,args.dt)
    aa,ss,_,_=schedule(args.path,args.time+args.dt)
    exact=[aa*y+ss*n for n,y in zip(args.noise,args.target)]
    return {"calculation":"given_endpoints_conditional_path","path":args.path,"time":args.time,"dt":args.dt,
            "noise_endpoint":args.noise,"data_endpoint":args.target,"alpha":a,"sigma":s,"alpha_dot":da,"sigma_dot":ds,
            "position":current,"velocity":velocity,"Euler_next":advanced,"exact_conditional_next":exact,
            "local_error_L2":norm(difference(advanced,exact)),"interpretation":"端点已给定的条件路径；不是学习到的边缘速度或生成图像"}


def gaussian(method,nfe,start,mean,bias):
    stages={"euler":1,"midpoint":2,"rk4":4}[method]
    if not 1<=nfe<=4096 or nfe%stages:
        raise ValueError(f"{method}的nfe须为{stages}的正整数倍，且不超过4096")
    if len(start)!=len(mean) or not 1<=len(start)<=32:
        raise ValueError("start与mean需要相同长度，且每个数组有1至32个数")
    steps=nfe//stages; h=1/steps; calls=0; x=list(start)
    path=[{"step":0,"t":0.,"position":list(x)}]
    def field(t,z):
        nonlocal calls
        calls+=1
        s=(1-t)**2+t*t
        result=[mu+(2*t-1)/s*(value-t*mu) for mu,value in zip(mean,z)]
        result[0]+=bias
        return result
    for i in range(steps):
        t=i/steps
        k1=field(t,x)
        if method=="euler":
            x=plus(x,k1,h)
        elif method=="midpoint":
            k2=field(t+h/2,plus(x,k1,h/2));x=plus(x,k2,h)
        else:
            k2=field(t+h/3,plus(x,k1,h/3))
            k3=field(t+2*h/3,plus(x,[-a/3+b for a,b in zip(k1,k2)],h))
            k4=field((i+1)/steps,plus(x,[a-b+c for a,b,c in zip(k1,k2,k3)],h))
            x=plus(x,[(a+3*b+3*c+d)/8 for a,b,c,d in zip(k1,k2,k3,k4)],h)
        if i+1==steps or steps<=32 or (i+1)%math.ceil(steps/32)==0:
            path.append({"step":i+1,"t":(i+1)/steps,"position":list(x)})
    assert calls==nfe
    truth=plus(start,mean)
    same_field=list(truth);same_field[0]+=bias*math.sqrt(2)*math.asinh(1)
    solver_vector=difference(x,same_field);field_vector=difference(same_field,truth)
    return {"method":"rk4_3_8" if method=="rk4" else method,"steps":steps,"field_evaluations":calls,
            "start":start,"target_mean":mean,"added_first_coordinate_velocity_bias":bias,
            "numerical_endpoint":x,"true_field_exact_endpoint":truth,"used_field_exact_endpoint":same_field,
            "solver_error_vector":solver_vector,"given_field_bias_error_vector":field_vector,
            "endpoint_error_vector":difference(x,truth),"solver_error_L2":norm(solver_vector),
            "given_field_bias_error_L2":norm(field_vector),"endpoint_error_L2":norm(difference(x,truth)),
            "saved_path":path,"interpretation":"标准高斯独立端点路径的解析速度；bias是人为加入的场偏差，不是模型训练结果"}


def main(argv=None):
    parser=argparse.ArgumentParser(description="用可修改的小数组理解路径与求解误差；只用Python标准库，不训练模型。")
    sub=parser.add_subparsers(dest="command",required=True)
    common=argparse.ArgumentParser(add_help=False)
    common.add_argument("--output",type=Path,help="可选JSON输出文件；拒绝覆盖已有文件，默认只打印")
    p=sub.add_parser("pair",parents=[common],help="给定两个端点，计算位置、速度与一步更新")
    p.add_argument("--path",choices=["linear","cosine"],default="linear")
    p.add_argument("--time",type=finite_value,default=.25)
    p.add_argument("--dt",type=finite_value,default=.1)
    p.add_argument("--noise",type=finite_value,nargs="+",default=[2.,-1.,0.,3.])
    p.add_argument("--target",type=finite_value,nargs="+",default=[0.,3.,2.,-1.])
    for name,help_text in (("gaussian","给定准确高斯速度场，检查一次求解"),("budget","固定每种方法的NFE，比较Euler/中点/RK4")):
        p=sub.add_parser(name,parents=[common],help=help_text)
        p.add_argument("--nfe",type=int,default=16)
        p.add_argument("--start",type=finite_value,nargs="+",default=[1.,1.])
        p.add_argument("--mean",type=finite_value,nargs="+",default=[2.,-1.])
        p.add_argument("--bias",type=finite_value,default=0.,help="仅第一坐标速度加此常数")
        if name=="gaussian":p.add_argument("--method",choices=["euler","midpoint","rk4"],default="euler")
    args=parser.parse_args(argv)
    try:
        if args.output is not None and args.output.exists(): raise ValueError("输出路径已经存在，请换一个新文件名")
        if args.command=="pair": result=pair(args)
        elif args.command=="gaussian":result=gaussian(args.method,args.nfe,args.start,args.mean,args.bias)
        else:
            if args.nfe%4: raise ValueError("budget比较的nfe须为4的正整数倍")
            rows=[gaussian(m,args.nfe,args.start,args.mean,args.bias) for m in ("euler","midpoint","rk4")]
            result={"per_method_nfe":args.nfe,"total_field_evaluations":sum(r["field_evaluations"] for r in rows),"methods":rows}
        raw=Path(__file__).read_bytes()
        report={"created_at":datetime.now(timezone.utc).isoformat(),"mode":"new_standard_library_calculation",
                "script_sha256":hashlib.sha256(raw).hexdigest(),"python":sys.version.split()[0],"learned_model_runs":0,
                "optimizer_updates":0,"network_access":False,"result":result}
        text=json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
        if args.output is not None:
            args.output.parent.mkdir(parents=True,exist_ok=True)
            with args.output.open("x",encoding="utf8",newline="\n") as f:f.write(text)
        print(text,end="")
    except (ValueError,OSError) as exc:
        parser.error(str(exc))


if __name__=="__main__":main()
