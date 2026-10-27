"""Independent left-to-right interpreter. Does not import generator or rules."""
from common import require, integer

def interpret(tokens):
    require(type(tokens) is list and len(tokens)>=28 and (len(tokens)-4)%3==0, 'prompt shape')
    for t in tokens: integer(t,0,21,'token')
    require(tokens[0]==1 and tokens[-3]==4 and tokens[-1]==5, 'prompt framing')
    integer(tokens[-2],6,13,'query key')
    state, positions, first_keys = {}, {}, []
    for offset in range(1,len(tokens)-3,3):
        key, value, sep = tokens[offset:offset+3]
        integer(key,6,13,'event key');integer(value,14,21,'event value')
        require(sep==3, 'event separator')
        state[key] = value; positions[key] = offset+1
        if offset < 25: first_keys.append(key)
    require(sorted(first_keys)==list(range(6,14)), 'eight distinct initial drawers')
    key = tokens[-2]
    require(key in state, 'uninitialized query')
    return {'answer':state[key], 'evidence_position':positions[key],
            'distance':len(tokens)-1-positions[key], 'target':key-6}
