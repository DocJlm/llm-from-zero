"""Check stored LLaVA projector samples and compare the two geometry policies."""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
FOLDER = Path(__file__).resolve().parent/"part16-connector-record/llava"
LAB = ROOT/"labs/100-visual-language-connectors"


def check():
    report = json.loads((FOLDER/"report.json").read_bytes())
    data = json.loads((LAB/"real-model-inputs/dataset.json").read_bytes())
    policies = json.loads((LAB/"real-model-spec.json").read_bytes())["geometry_policies"]
    images = {row["image_id"]:row for row in data["images"]}
    singles = {(row["geometry"],row["image"]):row for row in report["rows"] if "image" in row}
    pairs = [row for row in report["rows"] if "diagnostic" in row]
    assert len(singles) == 24 and len(pairs) == 4 and not report["decoder_loaded"]
    differences = {}
    with np.load(FOLDER/"sampled-vectors.npz",allow_pickle=False) as arrays:
        assert len(arrays.files) == len(singles)*3
        for (policy, image), row in singles.items():
            key = policy+"-"+image
            selected = row["selected_patch_ids"]
            assert row["vision_shape"] == [1,577,1024] and row["projected_shape"] == [1,576,4096]
            assert arrays[key+"-vision"].shape == (3,1024)
            projected = arrays[key+"-projected"]
            assert projected.shape == (3,4096) and np.isfinite(projected).all()
            norms = arrays[key+"-projected-norms"]
            assert norms.shape == (576,) and np.isfinite(norms).all()
            np.testing.assert_allclose(np.linalg.norm(projected,axis=1),norms[selected],rtol=1e-5,atol=1e-6)
        for image, source in images.items():
            l,r = [p+"-"+image+"-projected" for p in policies]
            same_pixels = singles[(policies[0],image)]["pixels_sha256"] == singles[(policies[1],image)]["pixels_sha256"]
            delta = float(abs(arrays[l]-arrays[r]).max())
            assert same_pixels == (source["width"] == source["height"]) == (delta == 0)
            differences[image]=delta
    for row in pairs:
        d = np.array(row["slot_mean_abs_differences"])
        assert d.shape == (2,2) and np.array_equal(d.argmin(axis=1),[0,1])
        assert all(b-a == 576 for a,b in zip(row["span_starts"],row["span_ends_exclusive"],strict=True))
    return dict(single_conditions=len(singles),paired_conditions=len(pairs),
                max_abs_sampled_change_by_image=differences)


if __name__ == "__main__":
    print(json.dumps(check(),indent=2))
