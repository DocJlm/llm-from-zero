"""Closed instruction grammar. The network never receives scene/answer metadata."""
from spec import tokens,ALPHABET
def validate(command):
    if not isinstance(command,dict):raise ValueError('command object')
    op=command.get('op');keys={'color':{'op','cell','color'},'shape':{'op','cell','shape'},'delete':{'op','cell'},'add':{'op','cell','shape','color'},'label':{'op','slot','value'}}
    if op not in keys or set(command)!=keys[op]:raise ValueError('exact command fields')
    for key,limit in [('cell',4),('color',3),('shape',3),('slot',2)]:
        if key in command and (type(command[key]) is not int or not 0<=command[key]<limit):raise ValueError(key)
    if op=='label' and (not isinstance(command['value'],str) or len(command['value'])!=1 or command['value'] not in ('ABCD' if command['slot']==0 else '0123')):raise ValueError('one character in slot alphabet')
    return command
def encode(command):return tokens(validate(command))
def decode(ids):
    if not isinstance(ids,list) or len(ids)!=8 or any(type(x) is not int for x in ids) or ids[0]!=1 or ids.count(2)!=1:raise ValueError('8-token BOS/EOS grammar')
    end=ids.index(2)
    if any(ids[end+1:]):raise ValueError('PAD after EOS')
    a=ids[1:end]
    if len(a)==3 and a[0]==3:c={'op':'color','cell':a[1]-8,'color':a[2]-12}
    elif len(a)==3 and a[0]==4:c={'op':'shape','cell':a[1]-8,'shape':a[2]-15}
    elif len(a)==2 and a[0]==5:c={'op':'delete','cell':a[1]-8}
    elif len(a)==4 and a[0]==6:c={'op':'add','cell':a[1]-8,'shape':a[2]-15,'color':a[3]-12}
    elif len(a)==3 and a[0]==7 and 20<=a[2]<28:c={'op':'label','slot':a[1]-18,'value':ALPHABET[a[2]-20]}
    else:raise ValueError('operation grammar')
    return validate(c)
