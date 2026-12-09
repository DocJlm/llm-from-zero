"""Read the prefix of an illustrative token and compare validation branches statically."""
import ast
import base64
import json
from easy_vibe_backend import LANGS,static_blocks,finish
from easy_vibe_locales import verify,save


def inspect(lines,rows,widgets,fences):
    assert len(rows)==712 and len(widgets)==14 and len(fences)==42
    assert sum(t.startswith("## ") for _,t in rows)==8
    blocks,trees=static_blocks(lines,fences)
    error,=[b for b in blocks if "error" in b]
    assert error["error"]=="IndentationError"
    assert lines[error["line"]-2].strip().startswith("if bcrypt.checkpw(")
    assert lines[error["line"]-1].strip().startswith("#")

    example,=[(i,t) for i,t in rows if t.startswith("eyJ")]
    segments=example[1].split(".")
    assert len(segments)==3
    header,claims=[json.loads(base64.urlsafe_b64decode(s+"="*(-len(s)%4))) for s in segments[:2]]
    assert header=={"alg":"HS256","typ":"JWT"}
    assert claims==dict(user_id=123,role="admin",exp=1616239022)

    service,=[node for tree in trees.values() for node in tree.body
              if isinstance(node,ast.ClassDef) and node.name=="AuthService"]
    methods={f.name:f for f in service.body if isinstance(f,ast.FunctionDef)}
    def calls(name):
        return {ast.unparse(n.func):n.lineno for n in ast.walk(methods[name]) if isinstance(n,ast.Call)}
    issued={}
    for call in ast.walk(methods["_generate_tokens"]):
        if isinstance(call,ast.Call) and ast.unparse(call.func)=="jwt.encode":
            data=call.args[0]
            fields={key.value:val for key,val in zip(data.keys,data.values,strict=True)}
            kind=fields["type"].value
            assert kind not in issued
            issued[kind]=dict(line=call.lineno,keys=sorted(fields))
    assert set(issued)=={"access","refresh"}
    assert set(issued["access"]["keys"])-set(issued["refresh"]["keys"])=={"role"}
    checks={}
    for name in ("verify_token","refresh","logout"):
        fn=methods[name]
        predicates=[(n.lineno,ast.unparse(n.test)) for n in ast.walk(fn) if isinstance(n,ast.If)]
        uses=calls(name)
        assert "jwt.decode" in uses
        checks[name]=dict(definition=fn.lineno,conditions=predicates,decode=uses["jwt.decode"],
                          queries_revoked="db.is_token_blacklisted" in uses,
                          adds_revoked="db.add_to_blacklist" in uses)
    assert [cond for _,cond in checks["verify_token"]["conditions"]]==["db.is_token_blacklisted(payload['jti'])"]
    assert [cond for _,cond in checks["refresh"]["conditions"]]==["payload.get('type') != 'refresh'"]
    assert checks["logout"]["adds_revoked"] and not checks["refresh"]["queries_revoked"]
    return dict(blocks=blocks,example_line=example[0],header=header,claim_names=sorted(claims),
                signature_verified=False,issued=issued,methods=checks)


if __name__=="__main__":
    result=verify(__file__,"easy-vibe-root-37.jsonl",1,"appendix/4-server-and-backend/auth-authorization.md",
                  LANGS,inspect)
    finish(result,11)
    result.update(scope="按原缩进做独立编译检查，未执行片段。只读示例前两段，未验证签名。条件和调用只描述所列方法的直接语法，未解析依赖或测试服务。")
    save(__file__,result)
