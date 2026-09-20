import sys
sys.path.insert(0, "labs/40-gemma4")
from mechanisms import merge_rgb
from oracles import coordinate_image, pixels_direct

image = coordinate_image()
patches, xy = merge_rgb(image)
direct = pixels_direct(image, side=6)
print(patches.shape, xy.tolist())
print(patches[0, :6].tolist())
print((patches - direct).abs().max().item())
