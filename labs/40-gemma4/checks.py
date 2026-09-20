"""Run with Python; independent oracles, counterexamples and finite differences."""
import unittest
import torch
from mechanisms import (merge_rgb, TinyVision, frame_audio, project_audio, partial_rope,
    tied_kv, pack_kv, unpack_kv, causal_attention, CacheLayer, kv_budget, parameter_counts)
from oracles import (pixels_direct, vision_direct, audio_direct, rotation_matrix,
                     tied_direct, attention_direct, coordinate_image, head_fixture)


def close(a, b, atol=1e-10):
    torch.testing.assert_close(a, b, atol=atol, rtol=atol)


def difference(function, tensor, index, step=1e-5):
    plus, minus = tensor.detach().clone(), tensor.detach().clone()
    plus[index] += step
    minus[index] -= step
    return (function(plus) - function(minus)) / (2*step)


class PixelChecks(unittest.TestCase):
    def test_coordinate_oracle(self):
        image = coordinate_image()
        patches, xy = merge_rgb(image)
        close(patches, pixels_direct(image, 6), 0)
        self.assertEqual(xy.tolist(), [[0,0], [1,0], [0,1], [1,1]])
        self.assertEqual(patches[0, :6].tolist(), [0,1000,2000,1,1001,2001])

    def test_same_mean_different_space(self):
        image = coordinate_image()
        flipped = image.reshape(3,2,6,2,6).flip(4).reshape(3,12,12)
        a, _ = merge_rgb(image)
        b, _ = merge_rgb(flipped)
        close(a.mean(-1), b.mean(-1))
        self.assertGreater((a-b).abs().max().item(), 1)
        weight = torch.arange(108, dtype=torch.float64)
        self.assertGreater((a@weight-b@weight).abs().max().item(), 1)

    def test_shape_rejection(self):
        for image, p, g in [(torch.zeros(1,12,12),2,3), (torch.zeros(3,11,12),2,3),
                             (torch.zeros(3,12,12),0,3), (torch.zeros(3,0,12),2,3)]:
            with self.assertRaises(ValueError): merge_rgb(image,p,g)

    def test_full_input_chain_oracle(self):
        p, xy = merge_rgb(coordinate_image()/2200)
        model = TinyVision()
        close(model(p,xy)[0], vision_direct(p,xy,model), 5e-12)

    def test_padding_is_selected_out(self):
        model = TinyVision()
        p = torch.zeros(2,108,dtype=torch.float64)
        xy = torch.tensor([[0,0],[-1,-1]])
        output, valid = model(p,xy)
        self.assertGreater(output[1].abs().sum().item(), .01)
        self.assertEqual(output[valid].shape, (1,5))

    def test_invalid_position(self):
        for coords in [[-1,0], [4,0], [-2,-2]]:
            with self.assertRaises(ValueError):
                TinyVision()(torch.zeros(1,108,dtype=torch.float64), torch.tensor([coords]))

    def test_pixel_gradient(self):
        image = (coordinate_image()/2200).requires_grad_()
        model = TinyVision()
        p, xy = merge_rgb(image)
        model(p,xy)[0].square().sum().backward()
        numeric = difference(lambda a: vision_direct(pixels_direct(a,6),xy,model).square().sum(), image,(1,3,4))
        close(image.grad[1,3,4], numeric, 2e-7)

    def test_projection_gradient(self):
        p, xy = merge_rgb(coordinate_image()/2200)
        model = TinyVision()
        model(p,xy)[0].square().sum().backward()
        weight = model.patch_linear.weight
        old = weight.detach().clone()
        def scalar(candidate):
            with torch.no_grad(): weight.copy_(candidate)
            return vision_direct(p,xy,model).square().sum().detach()
        numeric = difference(scalar, old, (2,17))
        with torch.no_grad(): weight.copy_(old)
        close(weight.grad[2,17], numeric, 2e-7)


class AudioChecks(unittest.TestCase):
    def test_boundaries_and_mask(self):
        lengths = [0,1,639,640,641]
        frames, mask = frame_audio([torch.arange(n,dtype=torch.float64) for n in lengths])
        self.assertEqual(frames.shape,(5,2,640))
        self.assertEqual(mask.tolist(),[[False,False],[True,False],[True,False],[True,False],[True,True]])
        self.assertEqual(frames[-1,1,0].item(),640)
        self.assertEqual(torch.count_nonzero(frames[-1,1,1:]).item(),0)

    def test_samples_preserved(self):
        wave = torch.sin(torch.arange(1301,dtype=torch.float64)*.13)
        frames, mask = frame_audio([wave])
        close(frames.flatten()[:len(wave)], wave,0)
        self.assertEqual(int(mask.sum()),3)
        self.assertEqual(torch.count_nonzero(frames.flatten()[len(wave):]).item(),0)

    def test_empty_wave_contract(self):
        frames, mask = frame_audio([torch.empty(0,dtype=torch.float64)])
        self.assertEqual(frames.shape,(1,0,640))
        self.assertEqual(mask.shape,(1,0))

    def test_wrong_rate_and_rank(self):
        with self.assertRaises(ValueError): frame_audio([torch.ones(10)],sampling_rate=8000)
        with self.assertRaises(ValueError): frame_audio([torch.ones(2,10)])
        with self.assertRaises(ValueError): frame_audio([])

    def test_projection_oracle(self):
        frames, _ = frame_audio([torch.sin(torch.arange(641,dtype=torch.float64)*.03)])
        weight = torch.sin(torch.arange(1920,dtype=torch.float64).reshape(640,3)*.017)/640
        close(project_audio(frames,weight), audio_direct(frames,weight), 2e-12)

    def test_partial_frame_has_gradient(self):
        wave = torch.sin(torch.arange(641,dtype=torch.float64)*.03).requires_grad_()
        weight = torch.arange(640,dtype=torch.float64)[:,None]/640 + .1
        frames, mask = frame_audio([wave])
        project_audio(frames,weight)[mask].sum().backward()
        def oracle(w):
            padded = torch.cat((w,torch.zeros(639,dtype=torch.float64))).reshape(1,2,640)
            return audio_direct(padded,weight).sum()
        numeric = difference(oracle,wave,640,1e-6)
        close(wave.grad[640],numeric,2e-6)
        self.assertGreater(wave.grad[640].abs().item(),1e-8)


class KVChecks(unittest.TestCase):
    def test_explicit_rotation(self):
        raw,_,pos,_ = head_fixture()
        expected = torch.stack([rotation_matrix(16,p)@row for row,p in zip(raw,pos)])
        close(partial_rope(raw,pos),expected)
        close(partial_rope(raw,pos).square().sum(-1),raw.square().sum(-1))
        close(partial_rope(raw,pos)[:,2:8],raw[:,2:8],0)

    def test_frequency_denominator(self):
        x = torch.zeros(1,16,dtype=torch.float64); x[0,1]=1
        pos = torch.tensor([2.],dtype=torch.float64)
        angle = 2 / 1_000_000**(2/16)
        self.assertAlmostEqual(partial_rope(x,pos)[0,9].item(),__import__('math').sin(angle),12)

    def test_compact_reconstruction(self):
        raw,scale,pos,q = head_fixture()
        k,v = tied_kv(raw,scale,pos)
        kc,vc = unpack_kv(pack_kv(k,v),scale)
        ko,vo = tied_direct(raw,scale,pos)
        close(kc,ko); close(vc,vo)
        close(causal_attention(q,kc,vc),attention_direct(q,ko,vo),2e-11)

    def test_final_key_is_not_value(self):
        raw,scale,pos,q = head_fixture(); k,v = tied_kv(raw,scale,pos)
        self.assertGreater((k-v).abs().max().item(),.1)
        self.assertGreater((causal_attention(q,k,v)-causal_attention(q,v,v)).abs().max().item(),.001)

    def test_future_cannot_change_prefix(self):
        raw,scale,pos,q = head_fixture(); k,v = tied_kv(raw,scale,pos)
        before = causal_attention(q,k,v)
        changed = raw.clone(); changed[3:]+=17
        kn,vn = tied_kv(changed,scale,pos)
        close(before[:3],causal_attention(q,kn,vn)[:3],0)

    def test_raw_gradient_independent(self):
        raw,scale,pos,q = head_fixture(); raw.requires_grad_()
        k,v=tied_kv(raw,scale,pos); kc,vc=unpack_kv(pack_kv(k,v),scale)
        causal_attention(q,kc,vc).square().sum().backward()
        independent=raw.detach().clone().requires_grad_()
        ko,vo=tied_direct(independent,scale,pos)
        attention_direct(q,ko,vo).square().sum().backward()
        close(raw.grad,independent.grad,2e-10)

    def test_scale_gradient_finite_difference(self):
        raw,scale,pos,q = head_fixture(); scale.requires_grad_()
        k,v=tied_kv(raw,scale,pos); kc,vc=unpack_kv(pack_kv(k,v),scale)
        causal_attention(q,kc,vc).square().sum().backward()
        def scalar(s):
            ko,vo=tied_direct(raw,s,pos)
            return attention_direct(q,ko,vo).square().sum()
        close(scale.grad[1],difference(scalar,scale,1),2e-7)

    def test_representation_and_view_storage(self):
        raw,scale,pos,_=head_fixture(); k,v=tied_kv(raw,scale,pos)
        packed=pack_kv(k,v); kc,vc=unpack_kv(packed,scale)
        self.assertEqual(packed.numel(),100)
        self.assertEqual(k.numel()+v.numel(),160)
        self.assertEqual(packed.untyped_storage().nbytes(),800)
        self.assertEqual(vc.numel()*vc.element_size(),640)
        self.assertEqual(vc.untyped_storage().nbytes(),800)
        self.assertEqual(kc.untyped_storage().nbytes(),640)
        self.assertEqual(vc.clone().untyped_storage().nbytes(),640)

    def test_fraction_boundaries_and_rejection(self):
        raw,scale,pos,_=head_fixture()
        for fraction in [0.,1.]:
            k,v=tied_kv(raw,scale,pos,fraction)
            kc,vc=unpack_kv(pack_kv(k,v,fraction),scale,fraction)
            close(k,kc); close(v,vc)
        for fraction in [-1,.3,1.1,float('nan')]:
            with self.assertRaises(ValueError): partial_rope(raw,pos,fraction)


class AccountingChecks(unittest.TestCase):
    def test_local_budget_and_full_allocation(self):
        layers=[CacheLayer(2,16,3),CacheLayer(1,16,None,True)]
        full=kv_budget(layers,batch=2,length=10,bytes_per_element=2,retain_local_only=False,compact_global=False)
        compact=kv_budget(layers,batch=2,length=10,bytes_per_element=2,retain_local_only=True,compact_global=True)
        # Enumerate scalars in the two representations independently of the formula function.
        local=sum(1 for b in range(2) for t in range(3) for h in range(2) for kv in range(2) for d in range(16))*2
        global_=sum(1 for b in range(2) for t in range(10) for d in range(20))*2
        self.assertEqual(full['persistent_bytes'],3840)
        self.assertEqual(compact['persistent_bytes'],local+global_)
        self.assertEqual(compact['one_layer_full_key_payload_bytes'],640)
        self.assertEqual(compact['persistent_gib'],(local+global_)/1073741824)

    def test_short_sequence_window_and_not_tied(self):
        layers=[CacheLayer(1,16,99),CacheLayer(1,16,None,False)]
        a=kv_budget(layers,batch=1,length=2,bytes_per_element=2,retain_local_only=True,compact_global=True)
        self.assertEqual(a['persistent_bytes'],256)
        self.assertEqual(a['one_layer_full_key_payload_bytes'],0)

    def test_parameter_boundaries(self):
        counts=parameter_counts()
        self.assertEqual(counts['ple_e2'],2348810240)
        self.assertEqual(counts['ple_e4'],2818572288)
        # Independent named shape inventory; no meta/full-sized model allocation.
        shapes=[(6912,), (6912,), (3840,6912), (3840,), (3840,), (3840,),
                (1120,2,3840), (3840,), (3840,), (3840,3840)]
        self.assertEqual(counts['vision_total'],sum(__import__('math').prod(s) for s in shapes))
        self.assertEqual(counts['vision_total'],49922304)
        self.assertEqual(counts['vision_before_output_projection'],35176704)
        self.assertEqual(counts['audio_projection'],2457600)

    def test_sparse_ratio_is_not_topk_over_all(self):
        ratio=parameter_counts()['sparse_ffn_only']['ratio']
        self.assertAlmostEqual(ratio,11/131)
        self.assertGreater(ratio,8/128)

    def test_budget_rejects_invalid_units(self):
        with self.assertRaises(ValueError):
            kv_budget([CacheLayer(1,16)],batch=1,length=3,bytes_per_element=.5,
                      retain_local_only=True,compact_global=True)


if __name__ == '__main__':
    torch.set_num_threads(1)
    unittest.main(verbosity=2)
