import sys
sys.path.insert(0, "labs/40-gemma4")
import torch
from mechanisms import frame_audio

waves = [
    torch.arange(641, dtype=torch.float64),
    torch.arange(17, dtype=torch.float64),
]
frames, valid = frame_audio(waves)
print(frames.shape)
print(valid.tolist())
print(frames[0, 1, :3].tolist())
