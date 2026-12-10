"""Train twice with identical training/validation text and a changed, equal-length test split."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import train


def run(data_path):
    trainer = train.Trainer(data_path=data_path)
    trainer.start()
    trainer.train_until(trainer.config.steps)
    checkpoint = trainer.checkpoint()
    return checkpoint, trainer.report(include_test=True)


def probe():
    original = train.read_documents()
    marker = "☃"
    if any(marker in doc["text"] for doc in original):
        raise ValueError("The fixed probe marker must be absent from the original corpus.")
    modified = [dict(row, text=marker * len(row["text"])) if row["split"] == "test" else row for row in original]
    with TemporaryDirectory() as directory:
        path = Path(directory) / "changed-test.jsonl"
        path.write_bytes("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in modified).encode())
        first_state, first = run(train.DATA_PATH)
        second_state, second = run(path)

    different = sorted(k for k in first_state if not train.equal_state(first_state[k], second_state[k]))
    assert first_state.keys() == second_state.keys() and different == ["identity"]
    identity_changes = sorted(k for k, v in first["identity"].items() if second["identity"][k] != v)
    assert identity_changes == ["data_sha256"]
    assert first["evaluations"] == second["evaluations"] and first["selected"]["step"] == second["selected"]["step"]

    def test_result(report):
        data = report["data"]["test"]
        return dict(documents=len(data["documents"]), targets=data["targets"], unknown=data["unknown_targets"],
                    selected_test_mean_nll=report["selected"]["test"]["mean_nll"])

    before, after = test_result(first), test_result(second)
    assert before["targets"] == after["targets"] and before["documents"] == after["documents"]
    assert before["unknown"] < after["unknown"] == after["targets"] - after["documents"]
    assert before["selected_test_mean_nll"] != after["selected_test_mean_nll"]
    return dict(marker=marker, steps=first["step"], scheduled_evaluations=len(first["evaluations"]),
                selected_step=first["selected"]["step"], identical_checkpoint_fields=sorted(first_state.keys() - {"identity"}),
                different_identity_fields=identity_changes, original=before, changed=after)


if __name__ == "__main__":
    print(json.dumps(probe(), ensure_ascii=False, indent=2))
