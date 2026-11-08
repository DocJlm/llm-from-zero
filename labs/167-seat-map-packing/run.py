"""Read the two original seat maps and trace their image/text sequence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent


def read_map(name, identity):
    path = HERE / 'inputs' / (name + '.png')
    expected = identity['images'][name]
    if sha256(path.read_bytes()).hexdigest() != expected['sha256']:
        raise ValueError(f'Input identity mismatch: {path.name}')
    patch = identity['patch']
    colors = {tuple(rgb): int(label == 'open') for label, rgb in identity['palette'].items()}
    with Image.open(path) as image:
        if image.mode != 'RGB' or list(image.size) != expected['dimensions']:
            raise ValueError(f'Unexpected format or dimensions: {path.name}')
        rows = []
        for y in range(0, image.height, patch):
            row = []
            for x in range(0, image.width, patch):
                tile = image.crop((x, y, x+patch, y+patch)).getcolors()
                if len(tile) != 1 or tile[0][1] not in colors:
                    raise ValueError(f'Unexpected color in {name} at {x},{y}')
                row.append(colors[tile[0][1]])
            rows.append(row)
    return rows


def image_slots(name, rows):
    slots = []
    for index, row in enumerate(rows):
        for col in range(len(row)):
            slots.append({'image':name, 'row':index, 'col':col, 'id':10})
        slots.append({'image':name, 'row':index, 'id':13 if index == len(rows)-1 else 12})
    return slots


def masked_means(owners, values, separate):
    output = []
    for owner in owners:
        visible = [v for other, v in zip(owners, values) if not separate or owner == other]
        output.append(sum(visible)/len(visible))
    return output


def trace(order, budget, repaint_b, first_error):
    if order not in ('AB','BA') or budget < 0:
        raise ValueError('Choose AB or BA and a nonnegative window.')
    identity = json.loads((HERE / 'inputs/identity.json').read_bytes())
    maps = {name:read_map(name, identity) for name in order}
    if repaint_b:
        maps['B'] = [[0 for _ in row] for row in maps['B']]
    first, second = order
    # Stand-ins for fixed text positions, explicitly distinguishable from image markers.
    sequence = [{'text':'begin'}] + image_slots(first, maps[first])
    sequence += [{'text':'between-1'}, {'text':'between-2'}] + image_slots(second, maps[second])
    sequence += [{'text':f'question-{i+1}'} for i in range(3)]
    reserve = 4
    required = len(sequence) + reserve
    owners = [token['image'] for token in sequence if token.get('id') == 10]
    values = [maps[s['image']][s['row']][s['col']] for s in sequence if s.get('id') == 10]
    result = dict(order=order, repaint_B=repaint_b, window=budget, first_error=first_error,
                  prompt_slots=len(sequence), reserved_output=reserve, required=required,
                  fits=required<=budget, sequence=sequence)
    if required > budget:
        return result
    counts = {name:sum(map(sum, rows)) for name,rows in maps.items()}
    question1 = sum(maps[first][0])
    observed1 = question1 + int(first_error)
    result.update(open_counts=counts, features=values, owners=owners,
                  per_image_means=masked_means(owners,values,True),
                  unmasked_means=masked_means(owners,values,False),
                  turns=dict(reference=[question1, question1+counts[second]], first_reply=observed1,
                             second_from_reference=question1+counts[second],
                             second_from_own=observed1+counts[second]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--order', choices=('AB','BA'), default='AB')
    parser.add_argument('--window',type=int,default=32)
    parser.add_argument('--repaint-b',action='store_true',help='Mark every seat on B as occupied in memory.')
    parser.add_argument('--first-error',action='store_true',help='Add one to the first reply.')
    args = parser.parse_args()
    if args.window < 0:
        parser.error('Window must be nonnegative.')
    print(json.dumps(trace(args.order,args.window,args.repaint_b,args.first_error),indent=2))


if __name__ == '__main__':
    main()
