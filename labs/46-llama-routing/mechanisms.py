"""Original CPU mechanisms inspired by fixed Llama 4 reference code."""
import math
import torch
import torch.nn.functional as F

DTYPE = torch.float64


def example():
    x = torch.tensor([[1., -.4], [-.6, 1.2], [.8, .7]], dtype=DTYPE)
    router = torch.tensor([[1.1, -.5, .2], [-.3, .8, -.4]], dtype=DTYPE)
    a = torch.tensor([[[.7,-.2],[.4,.8]], [[-.5,.6],[.3,.9]], [[.2,.4],[.8,-.7]]],dtype=DTYPE)
    b = torch.tensor([[[.9,.1],[-.3,.6]], [[.6,-.4],[.2,.5]], [[-.8,.3],[.7,.4]]],dtype=DTYPE)
    c = torch.tensor([[[.8,-.4],[.2,.7]], [[.5,.9],[-.6,.3]], [[.3,-.2],[.4,.8]]],dtype=DTYPE)
    return x, router, a, b, c


def expert(x, a, b, c, bias=0.):
    return (F.silu(x @ a) * (x @ b)) @ c + bias


def route(x, router, a, b, c, k=1, mode='selected', bias=0.):
    if x.ndim != 2 or router.ndim != 2 or x.shape[1] != router.shape[0]:
        raise ValueError('x [tokens, width], router [width, experts] required')
    if type(k) is not int or not 1 <= k <= router.shape[1]:
        raise ValueError('k must be an integer from 1 through number of experts')
    if not all(torch.isfinite(v).all() for v in [x,router,a,b,c]):
        raise ValueError('finite inputs required')
    if mode not in ('selected','all_zero','output_gate'):
        raise ValueError('unknown mode')
    scores = x @ router
    # Stable tie order is an explicit lab convention, not a claim about upstream topk.
    indices = torch.argsort(scores,dim=-1,descending=True,stable=True)[:,:k]
    mask = torch.zeros_like(scores,dtype=torch.bool).scatter(1,indices,True)
    gates = torch.where(mask,torch.sigmoid(scores),torch.zeros_like(scores))
    outputs = []
    count = 0
    for t in range(x.shape[0]):
        total = .25*x[t]  # Explicit original linear shared branch.
        for e in range(router.shape[1]):
            if mode != 'all_zero' and not mask[t,e]:
                continue
            count += 1
            if mode == 'output_gate':
                total = total + gates[t,e]*expert(x[t],a[e],b[e],c[e],bias)
            else:
                total = total + expert(gates[t,e]*x[t],a[e],b[e],c[e],bias)
        outputs.append(total)
    return torch.stack(outputs), scores, gates, indices, count


def visibility(query_positions,key_positions,kind,chunk=3):
    if type(chunk) is not int or chunk <= 0:
        raise ValueError('positive integer chunk required')
    if kind not in ('global','chunk','sliding'):
        raise ValueError('unknown visibility kind')
    q = torch.as_tensor(query_positions,dtype=torch.int64)[:,None]
    k = torch.as_tensor(key_positions,dtype=torch.int64)[None,:]
    if (q < 0).any() or (k < 0).any():raise ValueError('positions must be nonnegative')
    mask = k <= q
    if kind == 'chunk': mask = mask & (k//chunk == q//chunk)
    if kind == 'sliding': mask = mask & (k > q-chunk)
    return mask


def query_multiplier(positions,floor_scale=4,scale=.1):
    if type(floor_scale) is not int or floor_scale <= 0 or not math.isfinite(scale):
        raise ValueError('positive integer floor_scale and finite scale required')
    p = torch.as_tensor(positions,dtype=DTYPE)
    if (p < 0).any() or (p != p.floor()).any():raise ValueError('nonnegative integer positions required')
    return 1 + scale * torch.log1p(torch.floor((p+1)/floor_scale))


def layer_kind(zero_based_layer,interval=4):
    if type(zero_based_layer) is not int or zero_based_layer < 0 or type(interval) is not int or interval<=0:
        raise ValueError('nonnegative layer and positive interval required')
    return 'global_nope' if (zero_based_layer+1)%interval==0 else 'chunk_rope'


def attend(q,k,v,query_positions,key_positions,kind='chunk',chunk=3,temperature=False):
    if q.ndim!=2 or k.ndim!=2 or v.ndim!=2 or q.shape[1]!=k.shape[1] or k.shape[0]!=v.shape[0]:
        raise ValueError('q/k [positions, key width], v [key positions, value width] required')
    if len(query_positions)!=len(q) or len(key_positions)!=len(k):raise ValueError('position count mismatch')
    if not all(torch.isfinite(z).all() for z in [q,k,v]):raise ValueError('finite attention input required')
    if temperature:q=q*query_multiplier(query_positions)[:,None]
    mask=visibility(query_positions,key_positions,kind,chunk)
    if not mask.any(dim=-1).all():raise ValueError('a query has no visible keys')
    scores=(q@k.T)/math.sqrt(q.shape[-1])
    probabilities=torch.softmax(scores.masked_fill(~mask,float('-inf')),dim=-1)
    return probabilities@v, probabilities


def cached_attention(q,k,v,parts,kind='chunk',chunk=3):
    if not parts or any(type(n) is not int or n<=0 for n in parts) or sum(parts)!=len(q):
        raise ValueError('positive segment lengths must cover the sequence exactly')
    outputs=[];start=0
    for n in parts:
        stop=start+n
        result,_=attend(q[start:stop],k[:stop],v[:stop],list(range(start,stop)),list(range(stop)),kind,chunk)
        outputs.append(result);start=stop
    return torch.cat(outputs)


def resource_ledger(batch=1,length=12,chunk=3,layers=8,interval=4,kv_heads=2,query_heads=4,head_dim=8,bytes_per_element=2):
    vals=[batch,length,chunk,layers,interval,kv_heads,query_heads,head_dim,bytes_per_element]
    if any(type(n) is not int or n<=0 for n in vals) or query_heads%kv_heads:
        raise ValueError('positive integers and query_heads divisible by kv_heads required')
    global_layers=layers//interval
    per_position=2*batch*kv_heads*head_dim
    full=per_position*length*layers
    ideal=per_position*(global_layers*length+(layers-global_layers)*min(length,chunk))
    temporary=2*batch*length*query_heads*head_dim
    return {'global_layers':global_layers,'chunk_layers':layers-global_layers,
            'full_preallocated_elements':full,'ideal_retained_elements_upper_bound':ideal,
            'one_layer_expanded_kv_elements':temporary,
            'full_preallocated_bytes':full*bytes_per_element,
            'ideal_retained_bytes_upper_bound':ideal*bytes_per_element,
            'one_layer_expanded_kv_bytes':temporary*bytes_per_element,
            'full_preallocated_gib':full*bytes_per_element/(2**30)}


def parameter_ledger(router, a, b, c, selected_indices, bytes_per_parameter=2):
    """Count independent named weight tensors, not FLOPs or peak memory.

    a/b are [experts, input, hidden], c is [experts, hidden, output=input].
    The lab's shared .25*x branch has no learnable parameters. A selected path
    uses every router weight and the selected experts; all experts stay resident.
    bytes_per_parameter is a conditional storage assumption, not tensor dtype.
    """
    if router.ndim != 2 or a.ndim != 3 or b.ndim != 3 or c.ndim != 3:
        raise ValueError('router [d,E], a/b [E,d,h], c [E,h,d] required')
    d, experts = router.shape
    hidden = a.shape[-1]
    if min(d, experts, hidden) <= 0 or a.shape != (experts, d, hidden) or b.shape != a.shape or c.shape != (experts, hidden, d):
        raise ValueError('positive compatible expert and router shapes required')
    if type(bytes_per_parameter) is not int or bytes_per_parameter <= 0:
        raise ValueError('positive integer bytes_per_parameter required')
    if selected_indices.ndim != 2 or selected_indices.dtype != torch.int64 or not 1 <= selected_indices.shape[1] <= experts or selected_indices.shape[0] == 0:
        raise ValueError('nonempty int64 selected_indices [tokens,k] required')
    rows = selected_indices.tolist()
    if any(any(i < 0 or i >= experts for i in row) or len(set(row)) != len(row) for row in rows):
        raise ValueError('each token must select distinct valid experts')
    per_expert = [a[e].numel() + b[e].numel() + c[e].numel() for e in range(experts)]
    selected = [sum(per_expert[e] for e in row) for row in rows]
    router_count = router.numel()
    all_experts = a.numel() + b.numel() + c.numel()
    resident = router_count + all_experts
    return {'conditions': {'input_width': d, 'hidden_width': hidden, 'experts': experts,
                           'selected_per_token': selected_indices.shape[1], 'bytes_per_parameter': bytes_per_parameter,
                           'sharing': 'independent named tensors; shared branch is constant .25*x'},
            'weight_shapes': {'router': list(router.shape), 'a': list(a.shape), 'b': list(b.shape), 'c': list(c.shape)},
            'selected_indices': rows, 'shared_parameters': 0, 'router_parameters': router_count,
            'parameters_per_expert': per_expert, 'all_expert_parameters': all_experts,
            'selected_expert_parameters_per_token': selected,
            'resident_parameters': resident,
            'used_parameter_set_per_token': [router_count + n for n in selected],
            'conditional_resident_weight_bytes': resident * bytes_per_parameter,
            'conditional_resident_weight_gib': resident * bytes_per_parameter / (2**30),
            'actual_weight_tensor_bytes': sum(t.numel() * t.element_size() for t in (router,a,b,c)),
            'scope': 'weight element counts only; not FLOPs, optimizer state, activations, KV, temporaries or peak memory'}


def parameter_counterexamples():
    x, r, a, b, c = example()
    first = parameter_ledger(r, a, b, c, route(x,r,a,b,c)[3])
    r2 = torch.tensor([[1.1,-.5,.2,.4,-.1,.7],[-.3,.8,-.4,.2,.6,-.2]], dtype=DTYPE)
    a2 = torch.full((6,2,1), .1, dtype=DTYPE)
    b2 = torch.full((6,2,1), .2, dtype=DTYPE)
    c2 = torch.full((6,1,2), .3, dtype=DTYPE)
    second = parameter_ledger(r2, a2, b2, c2, route(x,r2,a2,b2,c2)[3])
    return {'three_experts_width_two': first, 'six_experts_width_one': second,
            'comparison': 'same 18-element per-token parameter set, different 42/48-element resident weights; not equal capacity or speed'}
