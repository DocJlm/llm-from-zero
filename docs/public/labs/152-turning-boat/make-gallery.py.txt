"""Display actual exported frames and a separately labeled original reference."""
from pathlib import Path
import argparse, json
from PIL import Image, ImageDraw
from protocol import write_json, file_sha
from runtime_data import Data

def run(data_root, runs, out):
    runs, out = Path(runs), Path(out)
    out.mkdir(parents=True, exist_ok=False)
    data = Data(data_root, 'score')
    row = data.selected('diagnostic')[0]
    rid = row['id']
    displayed = [0, 1, 4, 8, 12]
    width, height = 7*112+226, 7*134+44
    image = Image.new('RGB', (width, height), '#f0eee8')
    draw = ImageDraw.Draw(image)
    draw.text((12, 10), 'Lab152 / actual 6-update diagnostic outputs / first frame is copied by protocol', fill='#1d272b')
    labels = ['original', 'condition']+[f'frame {f}' for f in displayed]
    for c, label in enumerate(labels):
        draw.text((230+c*112, 28), label, fill='#1d272b')
    records = []
    for index, (arm, condition) in enumerate([(a, c) for a in ['text', 'replace', 'concat'] for c in ['correct', 'mirror']]):
        root = runs/f'generate-{arm}-{condition}-v1'
        prediction = next(json.loads(line) for line in (root/'predictions.jsonl').read_bytes().splitlines() if json.loads(line)['id'] == rid)
        score = json.loads((runs/f'evaluate-{arm}-{condition}-v1/result.json').read_bytes())
        y = 48+index*134
        draw.text((12, y+20), f"{arm} / {condition}\nstrict: {score['counts']['strict_success']}/8\nreal model output", fill='#1d272b')
        arrays = [Image.fromarray(data.source(row)), Image.fromarray(data.source(row, condition))]
        for f in displayed:
            with Image.open(root/prediction['prediction']['frames'][f]) as frame:
                arrays.append(frame.copy())
        for c, frame in enumerate(arrays):
            image.paste(frame.resize((96, 96), Image.Resampling.NEAREST), (230+c*112, y))
        records.append({'arm': arm, 'condition': condition, 'id': rid, 'displayed_frame_indices': displayed,
                        'frame_sha256': [prediction['prediction']['frame_sha256'][f] for f in displayed]})
    y = 48+6*134
    draw.text((12, y+20), 'rule reference\nnot a model output', fill='#1d272b')
    targets = data.target(row)
    arrays = [Image.fromarray(data.source(row)), Image.fromarray(data.source(row))]+[Image.fromarray(targets[f]) for f in displayed]
    for c, frame in enumerate(arrays):
        image.paste(frame.resize((96, 96), Image.Resampling.NEAREST), (230+c*112, y))
    image.save(out/'contact.png')
    write_json(out/'index.json', {'kind': 'actual_neural_outputs_with_separate_rule_reference', 'id': rid, 'rows': records,
                                'shape': [width, height], 'source_frame_copied_not_model_reconstruction': True,
                                'reference_row_is_not_model_output': True, 'video_playback_observed': False,
                                'contact_sha256': file_sha(out/'contact.png'), 'new_neural_forwards': 0})
    write_json(out/'read-audit.json', data.audit.events)
    print({'gallery': str(out/'contact.png'), 'shape': [width, height], 'neural_rows': 6, 'reference_rows': 1})

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--runs', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    run(args.data, args.runs, args.out)
