"""Inspect the supplied examples without launching them. Enumerate an independent two-step model."""
import ast
from collections import Counter
from math import factorial
from easy_vibe_backend import LANGS,static_blocks,finish
from easy_vibe_locales import verify,save


def inspect(lines,rows,widgets,fences):
    assert len(widgets)==11 and len(fences)==32 and sum(t.startswith("## ") for _,t in rows)==8
    blocks,trees=static_blocks(lines,fences)
    error,=[b for b in blocks if "error" in b]
    assert error["error"]=="SyntaxError" and lines[error["line"]-1].strip()=="gunicorn -w 4 -k sync app:app"
    assert sum(b["kind"]=="go" for b in blocks)==2

    def locate(prefix):
        n,=[i for i,t in rows if t.startswith(prefix)]
        return n

    template=trees[max(trees)]
    expr,=[n.value for n in ast.walk(template) if isinstance(n,ast.Assign) and
           isinstance(n.targets[0],ast.Name) and n.targets[0].id=="urls"]
    assert isinstance(expr,ast.BinOp) and isinstance(expr.op,ast.Mult)
    addresses=ast.literal_eval(expr.left)
    copies=ast.literal_eval(expr.right)
    assert len(set(addresses))==len(addresses)==3 and copies==10
    assert all(url.startswith("https://api.github.com/") for url in addresses)
    assert "300" in lines[expr.end_lineno-1].split("#")[-1]
    args={}
    for node in ast.walk(template):
        if isinstance(node,ast.Call):
            for kw in node.keywords:
                if kw.arg in ("limit_per_host","concurrency","max_connections"):
                    assert kw.arg not in args
                    args[kw.arg]=dict(line=kw.lineno,value=ast.literal_eval(kw.value))
    assert {k:v["value"] for k,v in args.items()}==dict(limit_per_host=10,concurrency=20,max_connections=50)
    assert locate("self.ready = []")<locate("callback = self.ready.popleft()")
    stock=[locate("result = await db.fetch_one"),locate("stock, user = await"),
           locate('"UPDATE products SET stock = stock - 1 WHERE id = :id"')]
    assert stock==sorted(stock)
    return dict(blocks=blocks,inputs=len(addresses)*copies,comment_line=expr.end_lineno,
                limits=args,stock_lines=stock,wait_and_close=[locate("time.Sleep(3 * time.Second)"),locate("close(ch)")])


def orders(state):
    # 0 = unread, 1 = read, 2 = decision finished (including a rejection).
    if all(s==2 for s in state):
        yield ()
    for i,step in enumerate(state):
        if step<2:
            for tail in orders(state[:i]+[step+1]+state[i+1:]):
                yield ((i,step),)+tail


def apply(order,guard):
    left=1
    snapshots={}
    events=[]
    for i,step in order:
        if step==0:
            snapshots[i]=left
            action="read"
        elif snapshots[i]>0 and (not guard or left>0):
            left-=1
            action="accepted"
        else:
            action="declined"
        events.append(dict(request=i,action=action,seen=snapshots[i],remaining=left))
    return 1-left,events


def experiment(n):
    counts=Counter()
    guarded=Counter()
    examples={}
    for seq in orders([0]*n):
        accepted,trace=apply(seq,False)
        safe,safe_trace=apply(seq,True)
        counts[accepted]+=1
        guarded[safe]+=1
        examples.setdefault(accepted,dict(stale=trace,guarded=safe_trace))
    # Exactly k reads before the first decision. Pick their order, the decider,
    # then arrange the suffix with each untouched pair still in read-before-decide order.
    expected={k:factorial(n)//factorial(n-k)*k*factorial(2*n-k-1)//(2**(n-k)) for k in range(1,n+1)}
    total=factorial(2*n)//(2**n)
    assert counts==expected and guarded=={1:total} and counts.total()==total
    return dict(requests=n,orders=total,accepted=dict(counts),guarded=dict(guarded),examples=examples)


if __name__=="__main__":
    result=verify(__file__,"easy-vibe-root-37.jsonl",2,"appendix/4-server-and-backend/concurrency-async.md",
                  LANGS,inspect)
    finish(result,7)
    result.update(models=[experiment(n) for n in (2,3,4)],
                  scope="Python 仅编译与读取语法树，Go 只定位文本。模型每个请求先读后决策，拒绝也有一个决策位置。枚举计数不代表概率、数据库行为或实测吞吐。")
    save(__file__,result)
