"""Freeze artifact and staged gate requirements; no training or environment setup."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}

def main():
    dest = HERE / 'b-artifact-contract-v1.json'
    assert not dest.exists(), 'Keep frozen contract; create a new version for revisions'
    sources = ['B_SPEC_V1.md', 'B_INPUTS_V1.md', 'b-inputs-v1.json', 'b-layout-v1.json',
               'b-plan-v1.json', 'b_design.py', 'b_materials.py', 'b_contract.py',
               'results/materials-first-v1/report.json',
               'results/materials-first-v1/scorer-contract.json']
    artifacts = {
        'first_stage_train': ['manifest.json', 'resolved-config.json', 'train.jsonl',
                              'checkpoints/step-{0,300,1500,3000}.pt', 'checkpoints/COMMITTED.json'],
        'first_stage_reconstruct': ['manifest.json', 'reconstruction-rgb-f32.npy',
                                    'per-image.jsonl', 'metrics.json', 'contact.png'],
        'latent_cache': ['manifest.json', 'scale.json', 'terminal-kl.json',
                         '{train,dev,combination_holdout}-u-f32.npy',
                         '{train,dev,combination_holdout}-z-f32.npy',
                         '{train,dev,combination_holdout}-ids.json'],
        'denoiser_train': ['manifest.json', 'resolved-config.json', 'train.jsonl',
                           'checkpoints/step-{0,ceilNdiv10,ceilNdiv2,N}.pt', 'checkpoints/COMMITTED.json'],
        'denoising_diagnostic': ['manifest.json', 'per-image.jsonl', 'metrics.json', 'noise-inputs.json'],
        'sample': ['manifest.json', 'initial-noise-ref.json', 'terminal-state-f32.npy',
                    'generated-rgb-f32.npy', 'slots.jsonl', 'metrics.json', 'contact.png', 'pngs/{global_id}.png'],
        'initial_denoiser_control': ['manifest.json', 'initial-noise-ref.json', 'terminal-state-f32.npy',
                                     'generated-rgb-f32.npy', 'slots.jsonl', 'metrics.json', 'contact.png', 'pngs/{global_id}.png'],
        'resume_diagnostic': ['manifest.json', 'continuous/train.jsonl', 'continuous/final.pt',
                              'interrupted/train.jsonl', 'interrupted/step-7.pt',
                              'interrupted/final.pt', 'comparison.json', 'checkpoints/COMMITTED.json']
    }
    contract = {
      'version': 'lab110-b-artifact-contract-v1', 'created_at': datetime.now(timezone.utc).isoformat(),
      'scope': 'frozen requirements only; not produced model artifacts',
      'sources': [identity(HERE / f) for f in sources],
      'execution': {'runtime_gate_satisfied': False, 'model_jobs_executed': 0, 'actual_results': None,
                    'full_runner_present': False, 'automatic_launch_requested': False},
      'directory': 'results/b-runs-v1/{job_id}/{attempt_id}/',
      'attempt_policy': 'new directory per attempt; never overwrite prior evidence',
      'global_gate': ['resolved_environment_lock_with_wheel_hashes', 'implementation_source_hashes',
                     'all_16_layouts_construct_shape_count_finite_forward_backward',
                     'condition_factorization_and_joint_null', 'all_channels_cfg_and_ddim_times',
                     'input_isolation_and_scale_roundtrip_mechanism',
                     'failure_checkpoint_resume_implementation', 'D_resource_envelope'],
      'dependency_gate': 'all explicit plan dependencies completed and their artifacts hash-verified',
      'dynamic_gates': {
        'first_stage_train': ['global_gate', 'materials_identity'],
        'first_stage_reconstruct': ['global_gate', 'AE_final_finite_and_identity'],
        'latent_cache': ['global_gate', 'AE_final_finite_and_identity', 'train_only_scale_finite_positive'],
        'LAT_denoiser_and_sampling_and_resume': ['global_gate', 'cache_scale_and_AE_identity',
                                               'actual_train_latent_terminal_KL_le_0.01'],
        'PIX_denoiser_and_sampling_and_resume': ['global_gate', 'pixel_terminal_KL_le_0.01']},
      'no_dependency_cycle': 'AE does not depend on a latent cache; resume jobs do not require their own completion',
      'artifacts_by_kind': artifacts,
      'common_inputs': {
        'directory': 'results/b-runs-v1/common-inputs/',
        'files': ['manifest.json', 'environment-lock.json', 'schedule-f64.json', 'schedule-f32.npy',
                  'sampling-{LAT,PIX}-seed-{11,22}-noise-f32.npy',
                  'diagnostic-{LAT,PIX}-{train,dev,combination_holdout}-t-{1,2,8,32,64,128,192,256}-noise-f32.npy'],
        'write_policy': 'content identity reused; verify immutable files before every attempt'},
      'manifest_fields': ['job_id', 'attempt_id', 'status', 'started_at', 'ended_at', 'source_hashes',
                          'environment_hash', 'input_hashes', 'dependency_artifact_hashes', 'output_hashes',
                          'planned_counts', 'actual_counts', 'error'],
      'slot_fields': ['global_id', 'condition_id', 'condition', 'slot', 'training_seed', 'sampling_seed',
                      'valid_input', 'template_valid', 'full_condition_success', 'endpoint_success',
                      'relation_diagnostic', 'global_rmse', 'requested_condition_rmse', 'endpoint_rmse',
                      'matched_mode', 'endpoint_equivalent_modes', 'components', 'reason', 'display_png'],
      'diagnostic_row_fields': ['id', 'split', 'math_time', 'network_index', 'weights', 'conditions',
                               'noise_ref_sha256', 'epsilon_mse', 'valid', 'reason'],
      'array_contracts': {
        'training_input': 'float32 NCHW; only train split permitted',
        'cached_u_and_z': 'float32 NCHW (N,4,8,8), separate split files, ID order',
        'reconstruction_rgb': 'float32 NHWC (512,32,32,3), full library ID order',
        'sample_terminal_state': 'float32 NCHW (1024,C,I,I), all planned slots',
        'sample_rgb': 'float32 NHWC (1024,32,32,3), all planned slots',
        'invalid_arrays': 'retain nonfinite values in NPY; no invalid JSON numbers',
        'serialization': 'NPY allow_pickle=false; JSON UTF-8 allow_nan=false; hashes cover actual bytes'},
      'checkpoint_fields': ['model', 'ema_if_denoiser', 'optimizer', 'completed_updates', 'epoch',
                            'permutation', 'cursor', 'local_generators', 'python_rng', 'numpy_rng',
                            'torch_cpu_rng', 'used_cuda_rngs', 'config_hashes', 'source_hashes',
                            'materials_cache_scale_hashes', 'resolved_environment', 'precision'],
      'checkpoint_commit': 'whole successful global update only; tempfile flush/fsync -> atomic replace -> hash COMMITTED manifest',
      'resume_comparison': {'models': 4, 'continuous_updates': 20, 'interrupted_updates': [7,13],
                            'total_updates': 160, 'scope': 'same resolved CPU FP32 environment',
                            'bitwise': ['model', 'ema', 'optimizer', 'step', 'data_cursor', 'RNG_states',
                                        'loss_and_batch_summaries_updates_8_to_20'],
                            'excluded': ['wall_clock', 'temporary_path']},
      'diagnostic_totals': {'jobs': 63, 'images_per_job': 512, 'times': 8, 'weights': 2,
                            'condition_modes': 2, 'batch': 32,
                            'sample_forwards': 1032192, 'network_calls': 32256},
      'sampling_totals': {'jobs': 280, 'planned_slots': 286720,
                         'branch_sample_evaluations': 25624576, 'network_api_calls': 536576,
                         'latent_decoder_images': 260096, 'model_results': None},
      'evaluation': {'mode_histogram_bins': 17, 'condition_denominator': 32,
                     'seen_train_target_modes': 12, 'seen_dev_modes': 4, 'legal_modes': 16,
                     'wrong_condition_and_invalid': 'failure bin', 'nan_json': False,
                     'best_of_filter': False, 'checkpoint_selection_by_holdout': False},
      'pending': ['complete B model runner and runtime gates if execution is chosen',
                  'C author protocol and artifact availability', 'D resources and distributed recovery',
                  'chapter section8, answers, interactions and formal acceptance']
    }
    dest.write_text(json.dumps(contract, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({'contract': identity(dest), 'job_kinds': len(artifacts), 'runtime_gate': False}))

if __name__ == '__main__':
    main()
