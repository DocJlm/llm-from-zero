"""CPU checks on coordinate labels, a scalar ReLU and a constructed message history."""
from hashlib import sha256
import json
from pathlib import Path
import platform

import torch
from torch.nn import functional as F


def patches(image, side):
    # NCHW. Inside each block, list one channel at a time, then row, then column.
    b,c,h,w = image.shape
    assert h%side==w%side==0
    rows,cols = h//side,w//side
    width = c*side*side
    blocks = F.unfold(image,kernel_size=side,stride=side).transpose(1,2)
    manual = image.reshape(b,c,rows,side,cols,side).permute(0,2,4,1,3,5).reshape(b,rows*cols,width)
    assert torch.equal(blocks,manual)
    rebuilt = F.fold(blocks.transpose(1,2),output_size=(h,w),kernel_size=side,stride=side)
    assert torch.equal(rebuilt,image)
    # A deterministic, non-trained projection to 768 values. Repeat coordinates if needed.
    indices=torch.arange(768)%width
    weights=F.one_hot(indices,num_classes=width).to(image.dtype)
    mapped=F.linear(blocks,weights)
    assert torch.equal(mapped,manual.index_select(2,indices))
    origins=blocks[0,:,0].to(torch.int64).tolist()
    assert origins==[i*side*w+j*side for i in range(rows) for j in range(cols)]
    return dict(side=side,grid=[rows,cols],blocks=list(blocks.shape),projected=list(mapped.shape),
                first_channel_origins=[origins[0],origins[1],origins[cols],origins[-1]],
                elements=blocks.numel(),recovered_exactly=True,order_equal=True)


def step(initial):
    w=torch.tensor(float(initial),requires_grad=True)
    optimizer=torch.optim.SGD([w],lr=0.125,momentum=0,weight_decay=0)
    def objective():
        return (torch.relu(2*w)-1).square()
    loss=objective()
    loss.backward()
    after_grad=w.item()
    grad=w.grad.item()
    assert after_grad==initial and loss.item()==1
    assert grad==(4.0 if initial>0 else 0.0)
    optimizer.step()
    assert w.item()==initial-0.125*grad
    assert objective().item()==(0 if initial>0 else 1)
    return dict(initial=initial,loss=loss.item(),after_backward=after_grad,
                gradient=grad,after_sgd=w.item(),new_loss=objective().item())


def history():
    messages=[(turn,role) for turn in range(1,13) for role in ("user","assistant")]
    recent=messages[-10:]
    turns=sorted({i for i,_ in recent})
    assert turns==[8,9,10,11,12]
    unit_cost=100
    # Cost shares, not character/token shares. No actual pricing data.
    revised=70*0.1+20+10
    assert unit_cost-revised==63
    return dict(turns=12,entries=len(messages),last_ten_entries_cover=turns,
                full_repeat_hit_cost_units=revised,baseline_cost_units=unit_cost)


if __name__=="__main__":
    assert __debug__
    torch.set_num_threads(1)
    image=torch.arange(3*224*224,dtype=torch.float32,device="cpu").reshape(1,3,224,224)
    report=dict(python=platform.python_version(),torch=torch.__version__,device=str(image.device),
                runner=sha256(Path(__file__).read_bytes()).hexdigest(),
                shapes=[patches(image,n) for n in (16,14)],steps=[step(n) for n in (1,-1)],window=history(),
                scope="坐标编号张量与固定选列矩阵，无图片内容和预训练模型。标量只做一次无动量无衰减 SGD。历史与费用是给定假设下的演算，未访问外部服务。")
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(report["shapes"],report["steps"],report["window"])
