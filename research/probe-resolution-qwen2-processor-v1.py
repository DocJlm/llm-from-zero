"""Offline CPU source-contract probes; no pretrained weights, generation, or OCR scoring."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import sys
import traceback
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / '.references/multimodal-resolution/qwen2-vl-code-v1/model'


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='research/resolution-qwen2-processor-probe-v1')
    args = parser.parse_args()
    output = (ROOT / args.out).resolve()
    assert output.is_relative_to(ROOT / 'research') and not output.exists()
    output.mkdir()
    shutil.copyfile(__file__, output / 'probe-source.py')
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    checks, observations = [], {}

    def check(name, actual, expected):
        passed = actual == expected
        checks.append(dict(name=name, actual=actual, expected=expected, passed=passed))
        assert passed, name

    def failure(name, callback, exception_type):
        try:
            callback()
        except Exception as error:
            check(name + '_exception_type', type(error).__name__, exception_type)
            observations[name] = dict(type=type(error).__name__, message=str(error))
        else:
            raise AssertionError(name + ' did not reject')

    try:
        import numpy as np
        import torch
        import transformers
        from PIL import Image
        from transformers import AutoProcessor, Qwen2TokenizerFast, Qwen2VLConfig, Qwen2VLProcessor
        from transformers.models.qwen2_vl.image_processing_qwen2_vl import Qwen2VLImageProcessor, smart_resize
        from transformers.models.qwen2_vl.configuration_qwen2_vl import Qwen2VLVisionConfig
        from transformers.models.qwen2_vl.modeling_qwen2_vl import (
            Qwen2VLModel, Qwen2VisionTransformerPretrainedModel, apply_multimodal_rotary_pos_emb,
        )
        torch.set_num_threads(1)
        torch.manual_seed(20261015)
        source_manifest = json.loads((ROOT / 'research/manifests/multimodal-resolution-qwen2-vl-code-v1.json').read_text(encoding='utf-8'))
        for record in source_manifest['code_files']:
            if 'installed_identity' in record:
                assert identity(ROOT / record['installed_identity']['path']) == record['installed_identity']
                assert record['installed_exact_match']

        auto = AutoProcessor.from_pretrained(MODEL, local_files_only=True, trust_remote_code=False, use_fast=False)
        tokenizer = Qwen2TokenizerFast.from_pretrained(MODEL, local_files_only=True)
        processor = Qwen2VLProcessor(auto.image_processor, tokenizer, auto.video_processor, chat_template=auto.chat_template)
        config = Qwen2VLConfig.from_pretrained(MODEL, local_files_only=True)
        carrier = SimpleNamespace(config=config)
        image_processor = processor.image_processor
        observations['runtime'] = dict(python=sys.version, executable=sys.executable,
            packages={name: importlib.metadata.version(name) for name in
                      ('torch', 'torchvision', 'transformers', 'numpy', 'pillow', 'tokenizers', 'jinja2')},
            auto_tokenizer_type=type(auto.tokenizer).__name__,
            selected_tokenizer_type=type(tokenizer).__name__, image_processor_type=type(image_processor).__name__,
            video_processor_type=type(auto.video_processor).__name__, video_preprocessing_executed=False,
            torch_source=str(Path(torch.__file__)), transformers_source=str(Path(transformers.__file__)))
        check('saved_model_pixel_bounds', [image_processor.min_pixels, image_processor.max_pixels], [3136, 12845056])
        blank = Qwen2VLImageProcessor()
        check('empty_constructor_pixel_bounds', [blank.min_pixels, blank.max_pixels], [3136, 1003520])
        custom_size = Qwen2VLImageProcessor(size={'shortest_edge': 784, 'longest_edge': 3136})
        check('v4573_constructor_size_mapping_is_overwritten', custom_size.size,
              {'shortest_edge': 3136, 'longest_edge': 1003520})
        custom_explicit = Qwen2VLImageProcessor(min_pixels=784, max_pixels=3136)
        check('explicit_pixel_kwargs_preserved', custom_explicit.size, {'shortest_edge': 784, 'longest_edge': 3136})
        for h, w, expected in [(224,224,[224,224]),(225,223,[224,224]),(70,70,[56,56]),
                               (98,98,[112,112]),(56,84,[56,84]),(1,200,[28,812])]:
            check(f'smart_resize_{h}x{w}', list(smart_resize(h,w)), expected)
        failure('aspect_201', lambda: smart_resize(1,201), 'ValueError')
        failure('zero_height', lambda: smart_resize(0,10), 'ZeroDivisionError')
        extreme = list(smart_resize(28,5600,min_pixels=784,max_pixels=784))
        check('extreme_ratio_budget_rounding_result', extreme, [28,392])
        check('extreme_ratio_output_exceeds_requested_max', extreme[0]*extreme[1] > 784, True)

        def original_image(h,w,offset):
            y,x,c = np.indices((h,w,3))
            return ((17*y+11*x+53*c+offset)%251).astype(np.uint8)

        def explicit_patch_oracle(array):
            h,w,_ = array.shape
            rows = []
            # Independently enumerate each source coordinate; do not reuse upstream reshape/transpose.
            for macro_y in range(h//28):
                for macro_x in range(w//28):
                    for patch_y in range(2):
                        for patch_x in range(2):
                            rows.append([int(array[macro_y*28+patch_y*14+dy, macro_x*28+patch_x*14+dx, channel])
                                         for channel in range(3) for time in range(2)
                                         for dy in range(14) for dx in range(14)])
            return np.asarray(rows,dtype=np.uint8)

        arrays = [original_image(56,84,0), original_image(84,56,7)]
        images = [Image.fromarray(a) for a in arrays]
        expected_patches = [explicit_patch_oracle(a) for a in arrays]
        prepared = image_processor(images=images, do_resize=False, do_rescale=False, do_normalize=False, return_tensors='np')
        check('two_image_grid_is_before_spatial_merge', prepared['image_grid_thw'].tolist(), [[1,4,6],[1,6,4]])
        check('pixel_values_is_flat_patch_rows', list(prepared['pixel_values'].shape), [48,1176])
        check('all_56448_source_coordinate_values_match', bool(np.array_equal(prepared['pixel_values'],np.concatenate(expected_patches))), True)
        chw = image_processor(images=[arrays[0].transpose(2,0,1)], input_data_format='channels_first',
                              do_resize=False, do_rescale=False, do_normalize=False, return_tensors='np')
        check('explicit_CHW_matches_PIL_RGB',bool(np.array_equal(chw['pixel_values'],expected_patches[0])),True)
        check('patch_count_helper_counts_unmerged', image_processor.get_number_of_image_patches(56,84,{}),24)
        constant = np.full((56,84,3), [255,128,0], dtype=np.uint8)
        normalized = image_processor(images=Image.fromarray(constant),return_tensors='np')['pixel_values']
        expected_channel = [(v/255.0-m)/s for v,m,s in zip([255,128,0], image_processor.image_mean, image_processor.image_std)]
        selected = normalized[0,[0,392,784]].tolist()
        check('normalization_channel_tolerance',bool(np.allclose(selected,expected_channel,rtol=0,atol=3e-7)),True)
        observations['normalization'] = dict(actual=selected,expected=expected_channel,tolerance=3e-7)
        np.savez_compressed(output/'coordinate-probe.npz',image_a=arrays[0],image_b=arrays[1],
                            actual_patches=prepared['pixel_values'],expected_patches=np.concatenate(expected_patches))

        messages=[{'role':'user','content':[{'type':'image'},{'type':'image'},
                                           {'type':'text','text':'第二张卡片的编号是什么？'}]}]
        prompt=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,add_vision_id=True)
        check('numbered_image_labels', ['Picture 1:' in prompt,'Picture 2:' in prompt], [True,True])
        inputs=processor(text=[prompt],images=images,return_tensors='pt',return_mm_token_type_ids=True)
        check('two_images_visual_token_count',int((inputs['input_ids']==config.image_token_id).sum()),12)
        check('two_images_start_end_tokens',[int((inputs['input_ids']==v).sum()) for v in [config.vision_start_token_id,config.vision_end_token_id]],[2,2])
        check('mm_type_ids_image_count',int(inputs['mm_token_type_ids'].sum()),12)
        failure('image_placeholder_more_than_images',lambda: processor(text=[prompt],images=images[:1]),'IndexError')
        extra=processor(text=['普通文字'],images=images,return_tensors='pt')
        check('extra_images_without_placeholders_returned_by_processor',
              [int((extra['input_ids']==config.image_token_id).sum()),len(extra['image_grid_thw'])],[0,2])
        injected=processor(text=[prompt+'<|placeholder|>'],images=images,return_tensors='pt')
        check('literal_placeholder_becomes_extra_visual_token',int((injected['input_ids']==config.image_token_id).sum()),13)
        failure('truncation_removes_visual_tokens',lambda: processor(text=[prompt],images=images,truncation=True,max_length=10),'ValueError')
        orphan=processor(text=['<|image_pad|>'],return_tensors='pt')
        check('literal_image_token_without_image_accepted_by_processor',int((orphan['input_ids']==config.image_token_id).sum()),1)
        failure('model_placeholder_guard_rejects_13_vs12',
            lambda: Qwen2VLModel.get_placeholder_mask(carrier,injected['input_ids'],
                torch.zeros((*injected['input_ids'].shape,4)),image_features=torch.zeros((12,4))), 'ValueError')
        observations['input_contract'] = dict(prompt=prompt, input_ids=inputs['input_ids'].tolist(),
            image_grid_thw=inputs['image_grid_thw'].tolist(),
            note='Extra/missing/reserved image markers require an outer contract. Tokenization truncation check alone is not an image-count validator.')

        image_id,start,end=config.image_token_id,config.vision_start_token_id,config.vision_end_token_id
        ids=torch.tensor([[7,start]+[image_id]*6+[end,8]])
        grid=torch.tensor([[1,4,6]])
        expected_positions=[[0,1,2,2,2,2,2,2,5,6], [0,1,2,2,2,3,3,3,5,6], [0,1,2,3,4,2,3,4,5,6]]
        positions,delta=Qwen2VLModel.get_rope_index(carrier,ids,image_grid_thw=grid)
        check('one_image_exact_3axis_positions',positions[:,0].tolist(),expected_positions)
        check('one_image_delta',delta.tolist(),[[-3]])
        padded=torch.cat([torch.full((1,3),tokenizer.pad_token_id),ids],dim=1)
        mask=torch.tensor([[0,0,0]+[1]*10])
        p2,d2=Qwen2VLModel.get_rope_index(carrier,padded,image_grid_thw=grid,attention_mask=mask)
        check('left_padding_keeps_valid_positions',p2[:,0,3:].tolist(),expected_positions)
        check('left_padding_delta_includes_full_length',d2.tolist(),[[-6]])
        check('decode_next_position_after_left_pad',13+int(d2[0,0]),7)
        two_ids=torch.tensor([[7,start]+[image_id]*6+[end,8,start]+[image_id]*6+[end,9]])
        two_grid=torch.tensor([[1,4,6],[1,6,4]])
        expected_two=[expected_positions[0][:8]+[5,6,7]+[8]*6+[11,12],
                      expected_positions[1][:8]+[5,6,7]+[8,8,9,9,10,10]+[11,12],
                      expected_positions[2][:8]+[5,6,7]+[8,9,8,9,8,9]+[11,12]]
        p3,d3=Qwen2VLModel.get_rope_index(carrier,two_ids,image_grid_thw=two_grid)
        check('two_different_image_grids_positions',p3[:,0].tolist(),expected_two)
        check('two_image_delta',d3.tolist(),[[-6]])
        observations['position_calculation'] = dict(single=positions.tolist(),single_delta=delta.tolist(),
            padded=p2.tolist(),padded_delta=d2.tolist(),two=p3.tolist(),two_delta=d3.tolist(),
            method='Real installed unbound indexing method with a config-only carrier; no model parameters instantiated.')

        q=torch.arange(1,9,dtype=torch.float64).reshape(1,1,1,8)
        cos=torch.tensor([1.,0.,-1.],dtype=torch.float64).reshape(3,1,1,1).expand(3,1,1,8)
        sin=torch.tensor([0.,1.,0.],dtype=torch.float64).reshape(3,1,1,1).expand_as(cos)
        q_rot,k_rot=apply_multimodal_rotary_pos_emb(q,2*q,cos,sin,[1,1,2])
        check('mrope_section_list_repetition_q',q_rot.flatten().tolist(),[1.,-6.,-3.,-4.,5.,2.,-7.,-8.])
        check('mrope_section_list_repetition_k',k_rot.flatten().tolist(),[2.,-12.,-6.,-8.,10.,4.,-14.,-16.])

        vision_config=Qwen2VLVisionConfig(depth=1,embed_dim=8,hidden_size=12,mlp_ratio=2,num_heads=2,
            in_channels=3,patch_size=14,spatial_merge_size=2,temporal_patch_size=2,attn_implementation='eager')
        vision=Qwen2VisionTransformerPretrainedModel(vision_config).eval()
        pixel=inputs['pixel_values'].float()
        with torch.no_grad():
            features=vision(pixel,two_grid)
            changed=pixel.clone();changed[24:]+=0.5
            altered=vision(changed,two_grid)
        check('random_visual_output_shape',list(features.shape),[12,12])
        check('packed_second_image_cannot_change_first_image_features',bool(torch.equal(features[:6],altered[:6])),True)
        check('second_image_features_actually_change',bool((features[6:]-altered[6:]).abs().max()>0),True)
        observations['random_visual_module'] = dict(parameters=sum(p.numel() for p in vision.parameters()),
            seed=20261015,first_image_max_difference=float((features[:6]-altered[:6]).abs().max()),
            second_image_max_difference=float((features[6:]-altered[6:]).abs().max()),
            limits='One random small eager CPU visual module; no pretrained model or generation quality.')
        np.savez_compressed(output/'index-and-visual-probe.npz',single_positions=positions.numpy(),
                            two_positions=p3.numpy(),random_features=features.numpy(),perturbed_features=altered.numpy())
        status='passed'
    except Exception as error:
        status='failed'
        observations['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),status=status,checks=checks,
        observations=observations,script=identity(output/'probe-source.py'),
        artifacts=[identity(p) for p in sorted(output.glob('*.npz'))],
        scope='Source-contract preflight, not Lab101 frozen inputs, OCR score, or pretrained model measurement',
        pretrained_weights_downloaded=False,pretrained_model_executed=False,remote_code_loaded=False,
        gpu_used=False,video_decoded=False)
    with (output/'report.json').open('x',encoding='utf-8',newline='\n') as f:
        json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(dict(status=status,checks=len(checks),report=identity(output/'report.json'),
                         failure=observations.get('failure')),ensure_ascii=False))
    if status!='passed':raise SystemExit(1)


if __name__=='__main__':
    main()
