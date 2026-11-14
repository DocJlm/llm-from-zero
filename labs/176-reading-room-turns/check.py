"""Check actual rendered strings and token IDs on both sides of a conversation boundary."""
import argparse
from itertools import product
from pathlib import Path

from run import SOURCES,load_tokenizer,render


def check(root):
    results = []
    for version in SOURCES:
        tok=load_tokenizer(root/version,version)
        for stage,mode,keep,prefix in product(('question','after-tool'),('default','low','direct'),(False,True),(False,True)):
            row=render(tok,stage,mode,keep,prefix)
            text=row['text']
            assert row['old_marker']==(version=='4.2' and keep)
            assert row['new_marker']==(version=='4.2' and stage=='after-tool')
            assert row['final_answer'] and row['tool_return']==(stage=='after-tool')
            assert text.count('{reasoning effort: low}')==int(version=='4.2' and mode=='low')
            if version=='4.2' and mode=='low':
                assert '这张桌子今天空闲吗？\n\n{reasoning effort: low}' in text
            if stage=='after-tool':
                wire = '<function=desk_status>' if version=='4.2' else '"name": "desk_status"'
                assert wire in text and '<tool_response>' in text
            if version=='4.1':
                suffix='<|start_of_role|>assistant<|end_of_role|>'
            else:
                suffix='<|im_start|>assistant\n'+('<think></think>' if mode=='direct' else '<think>\n')
            assert text.endswith(suffix)==prefix
            results.append(dict(version=version,stage=stage,mode=mode,keep_old=keep,generation_prefix=prefix,**row))
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--sources',type=Path,required=True)
    checked=check(parser.parse_args().sources)
    print(f'Checked {len(checked)} rendered conversations and token sequences.')
