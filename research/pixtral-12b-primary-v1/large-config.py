"""Read the published vocabulary and compare two fixed Pixtral image configurations."""
from hashlib import sha256
import json
from pathlib import Path
from google.protobuf import descriptor_pb2, descriptor_pool, message_factory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / '.references/pixtral-20261108'
LARGE = BASE / 'large'


def vocabulary(data):
    # ModelProto.pieces = field 1, repeated SentencePiece. Within the entry,
    # SentencePiece.piece = field 1 (string). Other fields are left uninterpreted.
    descriptor = descriptor_pb2.FileDescriptorProto(name='piece-inspection.proto', syntax='proto2')
    entry = descriptor.message_type.add(name='Entry')
    entry.field.add(name='piece', number=1, label=1, type=9)
    model = descriptor.message_type.add(name='Model')
    model.field.add(name='pieces', number=1, label=3, type=11, type_name='.Entry')
    pool = descriptor_pool.DescriptorPool()
    pool.Add(descriptor)
    obj = message_factory.GetMessageClass(pool.FindMessageTypeByName('Model'))()
    obj.ParseFromString(data)
    return [item.piece for item in obj.pieces]


def main():
    manifest = json.loads((ROOT / 'research/manifests/pixtral-large-2411-v1.json').read_bytes())
    for name, item in manifest['files'].items():
        assert sha256((LARGE / name).read_bytes()).hexdigest() == item['sha256'], name
    small = json.loads((BASE / 'params.json').read_bytes())
    large = json.loads((LARGE / 'params.json').read_bytes())
    pieces = vocabulary((LARGE / 'tokenizer.model.v7m1').read_bytes())
    assert len(pieces) == large['vocab_size'] == 32768
    keys = ['image_token_id','image_break_token_id','image_end_token_id']
    token_ids = {k:large['vision_encoder'][k] for k in keys}
    names = {k:pieces[v] for k,v in token_ids.items()}
    assert list(names.values()) == ['[IMG]', '[IMG_BREAK]', '[IMG_END]'], names
    assert [small['vision_encoder'][k] for k in keys] == [10,12,13]
    assert list(token_ids.values()) == [10,14,15]
    maximum = large['vision_encoder']['image_size'] // large['vision_encoder']['patch_size']
    slots = maximum*(maximum+1)
    ctx = large['max_position_embeddings']
    result = dict(large_pieces=len(pieces), large_ids=token_ids, large_pieces_by_use=names,
                  small_ids={k:small['vision_encoder'][k] for k in keys},
                  large_decoder_KV_bytes_per_BF16_position=2*2*large['n_layers']*large['n_kv_heads']*large['head_dim'],
                  maximum_square_slots=slots, image_only_capacity=ctx//slots,
                  positions_after_30_max_squares=ctx-30*slots, positions_after_31_max_squares=ctx-31*slots)
    assert ctx == 131072 and slots == 4160
    (HERE/'large-config.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(result)


if __name__ == '__main__':
    main()
