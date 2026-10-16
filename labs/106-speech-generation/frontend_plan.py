"""Plan complete, unmodified phoneme spans; no G2P, model, or audio execution."""

from hashlib import sha256
import json


SEPARATORS = frozenset(' /,.;:!?…—"()“”')
FIELDS = {'text', 'phonemes', 'vocab', 'max_phones', 'voice_rows', 'frontend_issues'}


def _validate(payload):
    if type(payload) is not dict or set(payload) != FIELDS:
        raise ValueError('payload must contain exactly the six contract fields')
    if type(payload['text']) is not str or not payload['text'].strip():
        raise ValueError('text must be a nonblank string')
    if type(payload['phonemes']) is not str:
        raise ValueError('phonemes must be a string')
    for field in ('text', 'phonemes'):
        try:
            payload[field].encode('utf-8')
        except UnicodeEncodeError as exc:
            raise ValueError('strings must contain valid Unicode scalar values') from exc
    vocab = payload['vocab']
    if type(vocab) is not dict or not vocab:
        raise ValueError('vocab must be a nonempty dict')
    for char, token in vocab.items():
        if type(char) is not str or len(char) != 1 or 0xD800 <= ord(char) <= 0xDFFF:
            raise ValueError('vocab keys must be single Unicode scalar values')
        if type(token) is not int or token <= 0:
            raise ValueError('vocab IDs must be positive integers; 0 is reserved')
    if len(set(vocab.values())) != len(vocab):
        raise ValueError('vocab IDs must be unique')
    if type(payload['max_phones']) is not int or not 1 <= payload['max_phones'] <= 510:
        raise ValueError('max_phones must be an integer in 1..510')
    if type(payload['voice_rows']) is not int or payload['voice_rows'] < 1:
        raise ValueError('voice_rows must be a positive integer')
    issues = payload['frontend_issues']
    if type(issues) is not list or any(type(x) is not str or not x.strip() for x in issues):
        raise ValueError('frontend_issues must be a list of nonblank strings')


def plan_phonemes(payload):
    """Return ready_for_model or blocked; never claim source-text/audio coverage."""
    _validate(payload)
    phones, vocab = payload['phonemes'], payload['vocab']
    result = {
        'status': 'blocked', 'error': None, 'details': None,
        'text': payload['text'], 'phonemes': phones,
        'text_sha256': sha256(payload['text'].encode('utf-8')).hexdigest(),
        'phonemes_sha256': sha256(phones.encode('utf-8')).hexdigest(),
        'vocab_sha256': sha256(json.dumps(vocab, ensure_ascii=False, sort_keys=True,
                                        separators=(',', ':')).encode('utf-8')).hexdigest(),
        'max_phones': payload['max_phones'], 'voice_rows': payload['voice_rows'],
        'chunks': [], 'phoneme_partition_complete': False,
        'text_coverage_verified': False, 'audio_complete': None,
    }

    def blocked(code, details):
        result['error'], result['details'] = code, details
        return result

    if payload['frontend_issues']:
        return blocked('frontend_reported_issue', list(payload['frontend_issues']))
    if not phones:
        return blocked('empty_phonemes', None)
    unknown = [{'offset': i, 'char': c} for i, c in enumerate(phones) if c not in vocab]
    if unknown:
        return blocked('unknown_phonemes', unknown)
    if all(c in SEPARATORS for c in phones):
        return blocked('only_separators', None)

    # Keep each complete separator run with its preceding non-separator run.
    # Leading separators belong to the first unit. No normalization or trimming.
    units = []
    start, seen_content = 0, False
    for i, char in enumerate(phones):
        if char not in SEPARATORS:
            seen_content = True
        if (seen_content and char in SEPARATORS and i + 1 < len(phones)
                and phones[i + 1] not in SEPARATORS):
            units.append((start, i + 1))
            start, seen_content = i + 1, False
    units.append((start, len(phones)))
    limit = payload['max_phones']
    oversized = [[a, b] for a, b in units if b - a > limit]
    if oversized:
        return blocked('indivisible_unit_too_long', oversized)

    spans = []
    start, end = units[0]
    for a, b in units[1:]:
        if b - start <= limit:
            end = b
        else:
            spans.append((start, end))
            start, end = a, b
    spans.append((start, end))
    invalid_voice = [[a, b] for a, b in spans if b - a > payload['voice_rows']]
    if invalid_voice:
        return blocked('voice_index_out_of_range', invalid_voice)
    chunks = [{'span': [a, b], 'text_span': None, 'phonemes': phones[a:b],
               'token_ids': [0, *[vocab[c] for c in phones[a:b]], 0],
               'voice_row': b - a - 1} for a, b in spans]
    # An invariant failure is an implementation error, never a successful prefix.
    if ''.join(c['phonemes'] for c in chunks) != phones:
        raise RuntimeError('phoneme partition lost or reordered input')
    result.update(status='ready_for_model', chunks=chunks, phoneme_partition_complete=True)
    return result
