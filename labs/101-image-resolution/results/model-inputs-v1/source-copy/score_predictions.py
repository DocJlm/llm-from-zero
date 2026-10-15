"""Literal transcription/number/attribution scoring; no substring rescue or model calls."""
from decimal import Decimal
import re
import unicodedata


def normalize(text):
    return ' '.join(unicodedata.normalize('NFKC',text).split())


NUMBER=r'[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)'


def number(text):
    return Decimal(text) if re.fullmatch(NUMBER,text) else None


def score(target,prediction,status='ok',finish_reason='eos'):
    eligible=status=='ok' and finish_reason!='length' and isinstance(prediction,str)
    result=dict(eligible=eligible,status=status,finish_reason=finish_reason,raw_prediction=prediction)
    if not eligible:return result
    expected=target['answer'];actual=normalize(prediction);wanted=normalize(expected)
    result.update(strict=prediction==expected,normalized=actual==wanted,normalized_prediction=actual)
    task=target['task']
    if task=='integer':result['numeric']=number(actual) is not None and number(actual)==number(wanted)
    elif task=='value_unit':
        match=re.fullmatch('('+NUMBER+r')\s*([A-Za-z]+)',actual)
        goal=re.fullmatch('('+NUMBER+r')\s*([A-Za-z]+)',wanted)
        result['numeric']=match is not None and Decimal(match[1])==Decimal(goal[1])
        result['unit']=match is not None and match[2]==goal[2]
    elif task=='id_value':
        parts=actual.split(':');goal=wanted.split(':')
        result['image_id']=len(parts)==2 and parts[0]==goal[0]
        result['numeric']=len(parts)==2 and number(parts[1]) is not None and number(parts[1])==number(goal[1])
    elif task=='unanswerable':result['abstention']=actual=='无法确定'
    return result
