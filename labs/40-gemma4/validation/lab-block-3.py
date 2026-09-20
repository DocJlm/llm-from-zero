import sys
sys.path.insert(0, "labs/40-gemma4")
from mechanisms import tied_kv, pack_kv, unpack_kv, causal_attention
from oracles import head_fixture

raw, scale, positions, query = head_fixture()
key, value = tied_kv(raw, scale, positions)
compact = pack_kv(key, value)
restored_key, restored_value = unpack_kv(compact, scale)
full = causal_attention(query, key, value)
restored = causal_attention(query, restored_key, restored_value)
print(compact.shape)
print((full - restored).abs().max().item())
