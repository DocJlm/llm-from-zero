"""Compare all supported seat-map scenarios with the hand-counted contract."""
from itertools import product
import json
from pathlib import Path
import sys

from run import trace

HERE = Path(__file__).resolve().parent


def check():
    rows = []
    cells = {'A':[1,0,1,0,0,1,1,0], 'B':[0,1,0,0,1,0,1,1]}
    first_row = {'A':2,'B':1}
    markers = {'A':[10,10,10,10,12,10,10,10,10,13],
               'B':[10,10,12,10,10,12,10,10,12,10,10,13]}
    for order,window,repaint,error in product(('AB','BA'),(31,32,33),(False,True),(False,True)):
        first, second = order
        result = trace(order,window,repaint,error)
        sequence = result['sequence']
        seq_ids = [s.get('id','text') for s in sequence]
        assert seq_ids == ['text',*markers[first],'text','text',*markers[second],'text','text','text']
        for name in order:
            tokens = [s for s in sequence if s.get('image') == name]
            assert [s['id'] for s in tokens] == markers[name]
            positions = [(s['row'],s['col']) for s in tokens if s['id']==10]
            width = 4 if name == 'A' else 2
            assert positions == [divmod(index,width) for index in range(8)]
        assert result['required'] == 32 and result['prompt_slots'] == 28 and result['reserved_output'] == 4
        assert result['fits'] == (window>=32)
        summary = dict(order=order,window=window,repaint_B=repaint,first_error=error,fits=result['fits'])
        if result['fits']:
            values = {'A':cells['A'], 'B':[0]*8 if repaint else cells['B']}
            assert result['features'] == values[first]+values[second]
            a = first_row[first] if first=='A' or not repaint else 0
            b = 0 if second=='B' and repaint else 4
            assert result['turns'] == {'reference':[a,a+b], 'first_reply':a+int(error),
                                      'second_from_reference':a+b, 'second_from_own':a+b+int(error)}
            for i,owner in enumerate(result['owners']):
                assert result['per_image_means'][i] == (0 if owner=='B' and repaint else 0.5)
                assert result['unmasked_means'][i] == (0.25 if repaint else 0.5)
            summary['turns'] = result['turns']
            summary['A_masked'] = result['per_image_means'][result['owners'].index('A')]
            summary['A_unmasked'] = result['unmasked_means'][0]
        else:
            assert 'turns' not in result and 'per_image_means' not in result
        rows.append(summary)
    return {'scenarios':len(rows),'fits':sum(r['fits'] for r in rows),
            'refused':sum(not r['fits'] for r in rows),'rows':rows}


if __name__ == '__main__':
    raw=(json.dumps(check(),indent=2)+'\n').encode()
    if sys.argv[1:] == ['--emit']:
        sys.stdout.buffer.write(raw)
    elif sys.argv[1:]:
        raise SystemExit('Use --emit to print the checked result.')
    else:
        if raw != (HERE/'reference.json').read_bytes():
            raise SystemExit('Reference does not match the current inputs and code.')
        print('24 scenarios checked: 16 fit, 8 refused.')
