"""Original teaching helpers: explicit population moments and evaluation preflight.

These are not I3D/FVD or VBench model implementations or upstream patches.
"""
import math
import numpy as np


def psd_sqrt(matrix):
    a = np.asarray(matrix, dtype=np.float64)
    if a.ndim != 2 or a.shape[0] != a.shape[1] or not np.isfinite(a).all():
        raise ValueError('Expected a finite square matrix')
    if not np.allclose(a, a.T, atol=1e-12, rtol=0):
        raise ValueError('Expected a symmetric covariance')
    eigenvalues, vectors = np.linalg.eigh((a + a.T) / 2)
    tolerance = 1e-12 * max(1.0, float(np.linalg.norm(a, ord=2)))
    if eigenvalues.min() < -tolerance:
        raise ValueError('Covariance is not positive semidefinite')
    return (vectors * np.sqrt(np.maximum(eigenvalues, 0))) @ vectors.T


def gaussian_squared_w2(mean_a, cov_a, mean_b, cov_b):
    a, b = np.asarray(mean_a, dtype=float), np.asarray(mean_b, dtype=float)
    ca, cb = np.asarray(cov_a, dtype=float), np.asarray(cov_b, dtype=float)
    if a.ndim != 1 or a.shape != b.shape or ca.shape != (a.size, a.size) or cb.shape != ca.shape:
        raise ValueError('Mean/covariance shapes disagree')
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('Nonfinite mean')
    ra = psd_sqrt(ca)
    psd_sqrt(cb)  # validate both, including singular covariances
    cross = psd_sqrt(ra @ cb @ ra)
    raw = float(np.sum((a-b)**2) + np.trace(ca+cb-2*cross))
    tolerance = 1e-10 * max(1.0, float(np.trace(ca+cb)), float(np.sum((a-b)**2)))
    if raw < -tolerance:
        raise ValueError('Unexpected negative distance')
    return max(0.0, raw)


def population_moments(features):
    x = np.asarray(features, dtype=np.float64)
    if x.ndim != 2 or not x.shape[0] or not x.shape[1] or not np.isfinite(x).all():
        raise ValueError('Expected a nonempty finite [clips, features] matrix')
    mean = x.mean(axis=0)
    centered = x - mean
    return mean, centered.T @ centered / len(x)  # ddof=0, deliberately explicit


def validate_scores(scores, required):
    if set(scores) != set(required):
        raise ValueError('Dimension coverage differs from the requested protocol')
    if not all(math.isfinite(float(value)) for value in scores.values()):
        raise ValueError('Nonfinite metric; retain failure instead of silently averaging')


def video_preflight(frame_count, fps, expected_ids, observed_ids, short_protocol=False):
    if type(frame_count) is not int or frame_count < 2:
        raise ValueError('Temporal evaluation requires at least two decoded frames')
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError('Expected a finite positive fps')
    if len(set(expected_ids)) != len(expected_ids) or len(set(observed_ids)) != len(observed_ids):
        raise ValueError('Duplicate sample identities')
    if set(expected_ids) != set(observed_ids):
        raise ValueError('Missing or extra sample; report coverage before a standard-suite score')
    duration = frame_count / fps
    if short_protocol and duration >= 5:
        raise ValueError('Outside the fixed original VBench short-video FAQ scope')
    return dict(frames=frame_count, fps=fps, constant_fps_duration=duration,
                first_to_last_timestamp=(frame_count-1)/fps, sample_count=len(expected_ids))
