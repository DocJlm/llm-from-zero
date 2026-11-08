"""Read-only checks on the pinned FIM paper, task files, model configs and tokenizer."""
import ast
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / '.references/codestral-fim-20261108'
MANIFEST = ROOT / 'research/manifests/codestral-fim-20261108.json'
for source in json.loads(MANIFEST.read_bytes())['sources']:
    data = (ROOT / source['cache']).read_bytes()
    assert len(data) == source['bytes'] and sha256(data).hexdigest() == source['sha256']
sys.path.insert(0, str(CACHE / 'python-deps'))
import sentencepiece as spm

processor = spm.SentencePieceProcessor(model_proto=(CACHE / '22b/tokenizer.model.v3').read_bytes())
assert processor.get_piece_size() == 32768
source = CACHE / 'common-v1.2.0/src/mistral_common/tokens/tokenizers/sentencepiece.py'
tree = ast.parse(source.read_text('utf8'))
v2, = [c for c in tree.body if isinstance(c, ast.ClassDef) and c.name == 'InstructTokenizerV2']
names = {'_encode_infilling', 'encode_fim'}
methods = [n for n in v2.body if isinstance(n, ast.FunctionDef) and n.name in names]
assert {n.name for n in methods} == names
namespace = {'Tokenized': SimpleNamespace}
code = 'from __future__ import annotations\n' + '\n'.join(ast.unparse(n) for n in methods)
exec(compile(code, str(source), 'exec'), namespace)


class TokenizerInput:
    BOS = processor.bos_id()
    PREFIX = processor.piece_to_id('[PREFIX]')
    SUFFIX = processor.piece_to_id('[SUFFIX]')
    _encode_infilling = namespace['_encode_infilling']
    encode_fim = namespace['encode_fim']

    def __init__(self):
        self.tokenizer = self

    def encode(self, text, bos, eos):
        assert not bos and not eos
        return processor.encode(text)

    def to_string(self, tokens):
        return ''.join(processor.id_to_piece(t) for t in tokens)


tokenizer = TokenizerInput()
prompts = [('def f(', 'return a + b'), ('', ''), ('x', ''), ('', 'tail'), ('中文', '🧩'),
           ('left', '    return 3'), ('left', '\n    return 3'), ('a[SUFFIX]', '[PREFIX]b')]
encodings = []
for prefix, suffix in prompts:
    value = tokenizer.encode_fim(SimpleNamespace(prompt=prefix, suffix=suffix))
    assert value.tokens[0:2] == [1, 13] and value.tokens.count(11) == value.tokens.count(13) == 1
    index = value.tokens.index(11)
    assert value.tokens[index + 1:] == processor.encode(prefix)
    assert value.tokens[2:index] == processor.encode('☺' + suffix)[2:]
    encodings.append({'prefix': prefix, 'suffix': suffix, 'ids': value.tokens, 'pieces': value.text})
assert encodings[0]['pieces'] == '<s>[SUFFIX]return▁a▁+▁b[PREFIX]▁def▁f('
assert encodings[1]['ids'] == [1, 13, 11]

datasets = {}
bench = CACHE / 'eval/data'
for path in sorted(bench.glob('*.gz')):
    rows = [json.loads(line) for line in gzip.decompress(path.read_bytes()).splitlines()]
    parent_counts = Counter()
    ast_by_parent = defaultdict(set)
    for row in rows:
        _, tag, parent, _ = row['task_id'].split('/')
        assert tag == 'HumanEval'
        parent_counts[parent] += 1
        program = row['prompt'] + row['canonical_solution'] + row['suffix']
        ast_by_parent[parent].add(sha256(ast.dump(ast.parse(program)).encode()).hexdigest())
    assert len(parent_counts) == 164 and len({r['task_id'] for r in rows}) == len(rows)
    datasets[path.name] = {
        'tasks': len(rows), 'parents': len(parent_counts), 'min_holes_per_parent': min(parent_counts.values()),
        'max_holes_per_parent': max(parent_counts.values()), 'empty_suffix': sum(not r['suffix'] for r in rows),
        'empty_middle': sum(not r['canonical_solution'] for r in rows), 'syntax_valid_reconstructions': len(rows),
        'parents_with_multiple_reconstructed_asts': sum(len(asts) != 1 for asts in ast_by_parent.values()),
    }
expected = sorted([1033, 5815, 1640, 164])
assert sorted(d['tasks'] for d in datasets.values()) == expected
loader = (CACHE / 'eval/human_eval_infilling/data.py').read_text('utf8')
missing = [name for name in ('HumanEval-RandomSpan.jsonl.gz', 'HumanEval-RandomSpanLight.jsonl.gz')
           if name in loader and not (bench/name).exists()]
assert len(missing) == 2
executor = CACHE / 'eval/human_eval_infilling/execution.py'
try:
    ast.parse(executor.read_text('utf8'))
except IndentationError as error:
    disabled_entry = {'exception': type(error).__name__, 'line': error.lineno, 'message': error.msg}
else:
    raise AssertionError('Recheck the pinned executor before revising this finding.')

cfg = json.loads((CACHE/'22b/config.json').read_bytes())
d, ff, heads, kv = (cfg[k] for k in ('hidden_size', 'intermediate_size', 'num_attention_heads', 'num_key_value_heads'))
assert d % heads == 0 and not cfg['tie_word_embeddings']
head = d // heads
layers = cfg['num_hidden_layers']
params = 2 * cfg['vocab_size'] * d + layers * (2*d*d + 2*d*kv*head + 3*d*ff + 2*d) + d
kv_bytes = layers * 2 * kv * head * cfg['max_position_embeddings'] * 2
assert kv_bytes == 7 * 2**30
mamba = json.loads((CACHE / 'mamba/config.json').read_bytes())
generation = json.loads((CACHE / 'mamba/generation_config.json').read_bytes())
assert mamba['eos_token_id'] == 0 and generation['eos_token_id'] == 2
try:
    def strict_constant(value):
        raise ValueError(value)
    json.loads((CACHE / 'mamba/config.json').read_bytes(), parse_constant=strict_constant)
except ValueError as error:
    assert str(error) == 'Infinity'
else:
    raise AssertionError('Expected the pinned nonstandard numeric constant.')

report = {
    'source_files_hashed': len(json.loads(MANIFEST.read_bytes())['sources']),
    'tokenizer': {'runtime': spm.__version__, 'probe': 'Two v1.2.0 methods with the published SentencePiece model; no generation.', 'cases': encodings},
    'datasets': datasets, 'missing_loader_filenames_at_fixed_commit': missing,
    'disabled_upstream_executor_parse': disabled_entry, 'benchmark_programs_executed': 0,
    'codestral_22b': {'shape_parameter_count': params, 'bf16_weight_bytes': params * 2,
                     'bf16_single_sequence_full_kv_bytes': kv_bytes},
    'mamba': {'model_config_eos': mamba['eos_token_id'], 'generation_config_eos': generation['eos_token_id'],
              'strict_json_invalid_token': 'Infinity'},
    'paper_table2_random_span_char_minus_line_pp': float((Fraction(321,1000)-Fraction(15,1000))*100),
}
out = Path(__file__).with_name('checks.json')
out.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
print('Verified four benchmark datasets, eight tokenizer inputs and two configuration formats.')
