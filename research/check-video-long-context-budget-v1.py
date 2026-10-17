"""Design arithmetic from pinned config; never allocates a model or measures memory."""
from pathlib import Path
from fractions import Fraction
from datetime import datetime, timezone
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / '.references/multimodal-video/qwen3vl-contract-v1/model/config.json'
OUT = ROOT / 'research/video-long-context-budget-v1.json'


def main():
    if OUT.exists():
        raise SystemExit('Preserve the first arithmetic receipt.')
    b = CONFIG.read_bytes()
    sha = hashlib.sha256(b).hexdigest()
    assert sha == 'bec4b3d446efa05807365c9e1cec03ac590836879d02f3a6da879971154bdd3b'
    config = json.loads(b)
    text, vision = config['text_config'], config['vision_config']
    assert (text['num_hidden_layers'], text['num_key_value_heads'], text['head_dim']) == (28, 8, 128)
    assert (vision['patch_size'], vision['temporal_patch_size'], vision['spatial_merge_size']) == (16, 2, 2)
    height = width = 448
    group_tokens = (height // vision['patch_size'] // vision['spatial_merge_size']) * (width // vision['patch_size'] // vision['spatial_merge_size'])
    visual = []
    for frames, expected in [(7200, 705600), (2048, 200704)]:
        groups = (frames + vision['temporal_patch_size'] - 1) // vision['temporal_patch_size']
        count = groups * group_tokens
        assert count == expected
        visual.append({'frames': frames, 'temporal_groups': groups, 'tokens_per_group': group_tokens,
                       'visual_tokens': count, 'context_limit_minus_visual_tokens': text['max_position_embeddings'] - count})
    bytes_per_scalar = 2
    per_token = 2 * text['num_hidden_layers'] * text['num_key_value_heads'] * text['head_dim'] * bytes_per_scalar
    assert per_token == 114688
    kv = []
    for length, expected_gib in [(32768, '7/2'), (131072, '14'), (262144, '28')]:
        nbytes = length * per_token
        gib = Fraction(nbytes, 2**30)
        assert gib == Fraction(expected_gib)
        kv.append({'sequence_length': length, 'bytes': nbytes, 'GiB_exact': str(gib), 'GiB': float(gib)})
    report = {'scope': 'Conditional design arithmetic only, not runtime allocation, benchmark, throughput or hardware recommendation',
              'created_at': datetime.now(timezone.utc).isoformat(),
              'source': {'path': CONFIG.relative_to(ROOT).as_posix(), 'bytes': len(b), 'sha256': sha,
                         'model_revision': '89644892e4d85e24eaac8bacfd4f463576704203'},
              'assumptions': {'batch': 1, 'post_resize_height': height, 'post_resize_width': width,
                              'dense_full_sequence_KV': True, 'KV_bytes_per_scalar': bytes_per_scalar,
                              'no_KV_quantization_offload_or_sharing': True,
                              'processor_automatic_resize_sampling_limits_not_simulated': True,
                              'visual_counts_exclude_timestamp_text_prompt_answer_and_padding': True,
                              'KV_counts_exclude_weights_activations_visual_encoder_and_allocator_overhead': True},
              'visual': visual, 'KV_bytes_per_token': per_token, 'KV': kv,
              'passed': True, 'model_or_processor_executed': False, 'device_memory_measured': False}
    with OUT.open('xb') as f:
        f.write((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'passed': True, 'visual_tokens': [x['visual_tokens'] for x in visual],
                      'KV_bytes_per_token': per_token, 'GiB': [x['GiB'] for x in kv], 'measurement': False}))


if __name__ == '__main__':
    main()
