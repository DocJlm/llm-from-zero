"""Finite C1 operations on supplied inputs. No expected-data or filesystem access."""
import math
import numpy as np
import torch
import torch.nn.functional as functional


class C1InputError(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def positive_int(value, name):
    if type(value) is not int:
        raise C1InputError('integer_type', f'{name} must be an integer, not {type(value).__name__}')
    if value <= 0:
        raise C1InputError('positive_dimension', f'{name} must be positive')
    return value


def validate_generator(grid, ratio):
    if not isinstance(grid, (list, tuple)) or len(grid) != 3:
        raise C1InputError('grid_shape', 'grid must have three dimensions')
    for index, size in enumerate(grid):
        positive_int(size, f'grid[{index}]')
    if type(ratio) not in (int, float):
        raise C1InputError('ratio_type', 'ratio must be a finite number')
    if not math.isfinite(ratio):
        raise C1InputError('ratio_finite', 'ratio must be finite')
    if not 0 < ratio < 1:
        raise C1InputError('ratio_range', 'ratio must be strictly between zero and one')
    spatial = grid[1] * grid[2]
    masked = int(ratio * spatial)
    if masked == 0 or masked == spatial:
        raise C1InputError('empty_mask_or_visible', 'rounded mask must leave both masked and visible positions')
    return tuple(grid), float(ratio)


def validate_target_masks(masks, token_count, batch_size=None):
    positive_int(token_count, 'token_count')
    if not isinstance(masks, list) or not masks:
        raise C1InputError('mask_shape', 'mask batch must be a nonempty list')
    if batch_size is not None and len(masks) != batch_size:
        raise C1InputError('mask_shape', 'mask batch does not match tensor batch')
    counts = []
    for row in masks:
        if not isinstance(row, list) or len(row) != token_count:
            raise C1InputError('mask_shape', 'mask length does not match token count')
        if any(type(x) not in (bool, int, float) or x not in (0, 1) for x in row):
            raise C1InputError('mask_value', 'mask values must be bool or zero/one')
        count = sum(bool(x) for x in row)
        if count == 0 or count == token_count:
            raise C1InputError('empty_mask_or_visible', 'target mask must leave masked and visible positions')
        counts.append(count)
    if len(set(counts)) != 1:
        raise C1InputError('unequal_mask_counts', 'each sample must have the same number of masked positions')
    return torch.tensor(masks, dtype=torch.bool, device='cpu')


def pack_coordinates(values, tubelet, patch):
    positive_int(tubelet, 'tubelet')
    positive_int(patch, 'patch')
    x = torch.tensor(values, dtype=torch.float64, device='cpu')
    if x.ndim != 5 or any(size <= 0 for size in x.shape):
        raise C1InputError('tensor_shape', 'coordinate input must have positive B,C,T,H,W dimensions')
    if not bool(torch.isfinite(x).all()):
        raise C1InputError('tensor_finite', 'coordinate input must be finite')
    b, c, t, h, w = x.shape
    if t % tubelet or h % patch or w % patch:
        raise C1InputError('tensor_divisibility', 'time and spatial dimensions must fit nonoverlapping blocks')
    nt, nh, nw = t // tubelet, h // patch, w // patch
    return (x.reshape(b, c, nt, tubelet, nh, patch, nw, patch)
            .permute(0, 2, 4, 6, 3, 5, 7, 1)
            .contiguous().reshape(b, nt * nh * nw, tubelet * patch * patch * c))


def normalize_channels(values, epsilon):
    if type(epsilon) not in (float, int) or not math.isfinite(epsilon) or epsilon <= 0:
        raise C1InputError('epsilon', 'epsilon must be positive and finite')
    x = torch.tensor(values, dtype=torch.float64, device='cpu')
    if x.ndim < 2 or x.shape[-2] < 2 or x.shape[-1] != 3:
        raise C1InputError('sample_shape', 'each patch needs at least two RGB samples')
    if not bool(torch.isfinite(x).all()):
        raise C1InputError('tensor_finite', 'samples must be finite')
    mean = x.mean(dim=-2, keepdim=True)
    variance = x.var(dim=-2, unbiased=True, keepdim=True)
    denominator = variance.sqrt() + epsilon
    return x, mean, variance, denominator, (x - mean) / denominator


def coordinate_payload(payload):
    packed = pack_coordinates(payload['coordinate_tensor'], payload['tubelet'], payload['patch'])
    mask = validate_target_masks(payload['masks'], packed.shape[1], packed.shape[0])
    labels = packed[mask].reshape(packed.shape[0], -1, packed.shape[-1])
    return packed, mask, labels


def execute(payload, upstream_mask_class=None):
    """Execute the requested computation; payload never contains expected results."""
    operation = payload['operation']
    if operation == 'upstream_tube_mask':
        grid, ratio = validate_generator(payload['grid'], payload['ratio'])
        seed = payload['seed']
        if type(seed) is not int or not 0 <= seed < 2**32:
            raise C1InputError('seed', 'seed must be a uint32 integer')
        if upstream_mask_class is None:
            raise C1InputError('source_missing', 'verified upstream mask class is required')
        state = np.random.get_state()
        try:
            np.random.seed(seed)
            generator = upstream_mask_class(grid, ratio)
            raw = generator()
        finally:
            np.random.set_state(state)
        mask = np.asarray(raw)
        rows = mask.reshape(grid[0], -1)
        return {'scope': 'actual_pinned_upstream_TubeMaskingGenerator',
                'seed': seed, 'numpy_version': np.__version__, 'raw_dtype': str(mask.dtype),
                'generator_repr': repr(generator), 'mask': mask.tolist(),
                'grid': list(grid), 'unique_values': np.unique(mask).tolist(),
                'total': int(mask.size), 'masked_per_time': int(rows[0].sum()),
                'masked': int(mask.sum()), 'visible': int(mask.size-mask.sum()),
                'all_time_masks_identical': bool(np.all(rows == rows[0]))}
    if operation == 'validate_generator':
        ratio = float('nan') if payload.get('ratio_special') == 'nan' else payload['ratio']
        validate_generator(payload['grid'], ratio)
        return {'accepted': True}
    if operation == 'validate_target_masks':
        validate_target_masks(payload['masks'], payload['token_count'])
        return {'accepted': True}
    if operation == 'pack_coordinates':
        packed = pack_coordinates(payload['coordinate_tensor'], payload['tubelet'], payload['patch'])
        return {'scope': 'project_CPU_float64_tensor_contract', 'shape': list(packed.shape),
                'packed': packed.tolist(), 'first_token': packed[0,0].tolist(),
                'first_scalar_by_token': packed[:,:,0].tolist(),
                'dtype': str(packed.dtype), 'device': str(packed.device)}
    if operation == 'mask_order':
        packed, mask, labels = coordinate_payload(payload)
        indices = torch.arange(packed.shape[1], device='cpu').expand(packed.shape[0], -1)
        visible = indices[~mask].reshape(packed.shape[0], -1)
        masked = indices[mask].reshape(packed.shape[0], -1)
        return {'scope': 'project_CPU_index_and_label_contract',
                'visible_indices': visible.tolist(), 'masked_indices': masked.tolist(),
                'decoder_order': torch.cat([visible, masked], dim=1).tolist(),
                'masked_label_shape': list(labels.shape), 'labels': labels.tolist(),
                'dtype': str(labels.dtype), 'device': str(labels.device)}
    if operation == 'channel_normalization':
        if payload.get('variance') != 'unbiased':
            raise C1InputError('variance_policy', 'this contract requires unbiased sample variance')
        raw, mean, variance, denominator, normalized = normalize_channels(payload['samples'], payload['epsilon'])
        return {'scope': 'project_CPU_float64_target_contract', 'raw_samples': raw.tolist(),
                'mean': mean.squeeze(-2).tolist(), 'unbiased_variance': variance.squeeze(-2).tolist(),
                'denominator': denominator.squeeze(-2).tolist(), 'normalized': normalized.tolist(),
                'epsilon': payload['epsilon'],
                'formula': '(x-mean)/(sqrt(unbiased_variance)+epsilon)',
                'dtype': str(normalized.dtype), 'device': str(normalized.device)}
    if operation == 'masked_mse':
        _, _, labels = coordinate_payload(payload)
        predictions = labels + payload['prediction_delta']
        errors = (predictions-labels).square()
        return {'scope': 'project_CPU_constructed_prediction_not_model_output',
                'labels': labels.tolist(), 'predictions': predictions.tolist(),
                'squared_errors': errors.tolist(), 'scalar_count': errors.numel(),
                'squared_error_sum': errors.sum().item(),
                'mean_squared_error': functional.mse_loss(predictions, labels).item(),
                'shape': list(labels.shape), 'dtype': str(labels.dtype), 'device': str(labels.device)}
    if operation == 'display_statistics':
        count = positive_int(payload['samples_per_patch'], 'samples_per_patch')
        samples = [[rgb[:] for _ in range(count)] for rgb in payload['constant_rgb']]
        raw, mean, variance, denominator, normalized = normalize_channels(samples, payload['epsilon'])
        predictions = torch.full_like(normalized, payload['normalized_prediction'])
        reconstructed = predictions * denominator + mean
        return {'scope': 'project_CPU_inverse_display_with_original_statistics_not_model_output',
                'raw': raw.tolist(), 'mean': mean.squeeze(-2).tolist(),
                'unbiased_variance': variance.squeeze(-2).tolist(),
                'denominator': denominator.squeeze(-2).tolist(),
                'normalized_targets': normalized.tolist(), 'predictions': predictions.tolist(),
                'reconstructed': reconstructed.tolist(), 'recovered_first_rgb': reconstructed[:,0].tolist(),
                'inverse_statistics_source': 'original_authored_patch_values',
                'dtype': str(reconstructed.dtype), 'device': str(reconstructed.device)}
    if operation == 'wrong_label_order':
        _, _, labels = coordinate_payload(payload)
        predictions = labels.clone()
        wrong = labels.flip(1)
        return {'scope': 'project_CPU_constructed_prediction_and_permuted_target',
                'predictions': predictions.tolist(), 'labels': labels.tolist(),
                'wrong_order_labels': wrong.tolist(),
                'correct_order_mse': functional.mse_loss(predictions, labels).item(),
                'wrong_order_mse': functional.mse_loss(predictions, wrong).item(),
                'dtype': str(labels.dtype), 'device': str(labels.device)}
    raise C1InputError('operation', f'Unsupported operation: {operation}')
