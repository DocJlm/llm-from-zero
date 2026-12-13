"""Replay the Notebook step schedule with a single parameter and counted CPU-only rows."""
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.update(USE_TORCH='1', USE_TF='0', USE_FLAX='0', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_DISABLE_TELEMETRY='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
                  TOKENIZERS_PARALLELISM='false', ACCELERATE_USE_CPU='true')
import accelerate
import torch
from transformers import Trainer, TrainerCallback, TrainingArguments, __version__

OUT = Path('.references/self-internlm-20261214')


class CountRows(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.scale = torch.nn.Parameter(torch.zeros(()))
        self.calls = 0

    def forward(self, input_ids, labels=None):
        self.calls += len(input_ids)
        return dict(loss=(self.scale*input_ids-labels).square().mean())


class CountSteps(TrainerCallback):
    def __init__(self):
        self.epochs = []
        self.last = (0, 0)

    def on_epoch_end(self, args, state, control, model=None, **kwargs):
        self.epochs.append(dict(steps=state.global_step-self.last[0], rows=model.calls-self.last[1],
                                progress=state.epoch))
        self.last = (state.global_step, model.calls)


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    torch.set_num_threads(1)
    model, counter = CountRows(), CountSteps()
    with TemporaryDirectory() as work:
        args = TrainingArguments(output_dir=work, use_cpu=True, num_train_epochs=3, per_device_train_batch_size=1,
                                 gradient_accumulation_steps=4, learning_rate=1e-4, optim='sgd', seed=23,
                                 report_to='none', disable_tqdm=True, save_strategy='no', logging_strategy='no')
        assert args.world_size == 1
        trainer = Trainer(model=model, args=args, callbacks=[counter],
                          train_dataset=[dict(input_ids=[1.], labels=[1.]) for _ in range(3729)])
        outcome = trainer.train()
    assert counter.epochs == [dict(steps=933, rows=3729, progress=1.0), dict(steps=933, rows=3729, progress=2.0),
                               dict(steps=930, rows=3720, progress=2+3720/3729)]
    assert outcome.global_step == 2796 and model.calls == 11178
    report = dict(script=sha256(Path(__file__).read_bytes()).hexdigest(), versions=dict(torch=torch.__version__,
                  accelerate=accelerate.__version__, transformers=__version__), per_epoch=counter.epochs,
                  steps=outcome.global_step, rows=model.calls, parameters=1, pretrained=False, synthetic=True)
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT/'schedule.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print(counter.epochs)


if __name__ == '__main__':
    main()
