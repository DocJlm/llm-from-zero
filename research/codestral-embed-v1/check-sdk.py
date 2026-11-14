"""Replay request serialization and parse two artificial batch rows without opening a connection."""
from hashlib import sha256
from importlib import import_module
from importlib.metadata import version
import json
from pathlib import Path

from mistralai.client.models import EmbeddingRequest, EmbeddingResponse
from pydantic import ValidationError

HERE = Path(__file__).resolve().parent
MANIFEST = HERE.parent / 'manifests/codestral-embed-20261114.json'


def main():
    assert version('mistralai') == '3.7.0'
    sources = json.loads(MANIFEST.read_bytes())
    for src in sources['files']:
        if src['file'].endswith('.py'):
            mod = import_module('mistralai.client.models.' + src['file'][:-3])
            raw = Path(mod.__file__).read_bytes().replace(b'\r\n', b'\n')
            assert sha256(raw).hexdigest() == src['sha256']

    model = 'codestral-embed-2505'
    def request(inputs, **options):
        return EmbeddingRequest(model=model, inputs=inputs, **options).model_dump(by_alias=True)

    single = request('def add(a, b): return a + b')
    assert single == {'model': model, 'input': 'def add(a, b): return a + b'}
    batch = ['def total(lines): return sum(lines)', 'def first(lines): return lines[0]']
    types = ['float', 'int8', 'uint8', 'binary', 'ubinary']
    cases = [request(batch, output_dimension=256, output_dtype=t) for t in types]
    assert all(r == {'model': model, 'input': batch, 'output_dtype': t, 'output_dimension': 256}
               for t, r in zip(types, cases))
    assert request(batch, output_dimension=None)['output_dimension'] is None
    rejected = False
    try:
        request(batch, output_dtype='float16')
    except ValidationError:
        rejected = True
    assert rejected
    local_dimension = request(batch, output_dimension=3073)['output_dimension']
    assert local_dimension == 3073

    # Rows deliberately arrive in reverse order. An index refers to an input slot.
    response = EmbeddingResponse.model_validate({
        'id': 'local-example', 'model': model, 'object': 'list',
        'usage': {'prompt_tokens': 0, 'total_tokens': 0},
        'data': [{'index': 1, 'embedding': [0, 255]}, {'index': 0, 'embedding': [128, 2]}],
    })
    ordered = sorted(response.data, key=lambda r: r.index)
    assert [r.index for r in ordered] == list(range(len(batch)))
    assert [r.embedding for r in ordered] == [[128, 2], [0, 255]]
    assert all(type(x) is float for r in ordered for x in r.embedding)
    result = dict(sdk=version('mistralai'), scope='Offline SDK classes; artificial response; no model or service.',
                  single=single, batch_requests=cases, explicit_null=True, rejected_dtype='float16',
                  locally_serialized_dimension=local_dimension, response_order=[r.index for r in response.data],
                  input_order=[r.embedding for r in ordered], parsed_element_type='float')
    (HERE/'sdk-results.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('Checked five request formats, omission vs null, local validation and two reverse-ordered rows.')


if __name__ == '__main__':
    main()
