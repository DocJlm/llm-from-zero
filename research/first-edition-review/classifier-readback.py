"""Read the NumPy classifier's saved run with independent scalar arithmetic."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

BUNDLE = ROOT / "docs/public/labs/math-ml/math-ml-v1.zip"


def encode(text, groups):
    return [sum(word in text.lower() for word in group) for group in groups]


def predict(mode, parameters, features, classes):
    if mode == "binary":
        assert len(parameters) == len(features) + 1
        z = sum(x*w for x,w in zip(features,parameters[:-1])) + parameters[-1]
        return [1/(1+math.exp(-z))]
    assert len(parameters) == (1+len(features))*classes
    z = [parameters[-classes+k] + sum(v*parameters[j*classes+k] for j,v in enumerate(features))
         for k in range(classes)]
    exps = [math.exp(v-max(z)) for v in z]
    return [v/sum(exps) for v in exps]


def replay(folder, mode):
    command = [sys.executable,"-B","-X","utf8","classification.py","--mode",mode,"--output-dir",mode]
    subprocess.run(command,cwd=folder,capture_output=True,check=True,timeout=60)
    run = read(folder/mode/"run.json")
    with (folder/mode/"history.csv").open(encoding="utf8",newline="") as stream:
        history = list(csv.DictReader(stream))
    split = {k:[r for r in run["records"] if r["split"] == k] for k in ("train","valid")}
    classes = len(run["class_names"])
    rate = run["configuration"]["learning_rate"]
    def prob(parameters, record):
        return predict(mode,parameters,encode(record["text"],run["keywords"]),classes)
    middle = 37
    theta = json.loads(history[middle]["parameters"])
    gradient = [0.0]*len(theta)
    for row in split["train"]:
        x = encode(row["text"],run["keywords"]) + [1]
        prediction = prob(theta,row)
        for k,p in enumerate(prediction):
            wanted = int(row["label"]==2) if mode=="binary" else int(row["label"]==k)
            for j,value in enumerate(x):
                gradient[j*len(prediction)+k] += (p-wanted)*value/len(split["train"])
    updated = [t-rate*g for t,g in zip(theta,gradient,strict=True)]
    assert int(history[middle+1]["step"]) == middle+1
    next_error = max(abs(a-b) for a,b in zip(updated,json.loads(history[middle+1]["parameters"]),strict=True))
    assert next_error < 1e-12 and len(history)==run["configuration"]["steps"]+1
    final = run["final"]["parameters"]
    assert json.loads(history[-1]["parameters"]) == final
    ids = []
    largest = 0.0
    for row,reference in zip(split["valid"],run["validation_probabilities"],strict=True):
        probs = prob(final,row)
        if mode == "binary":
            reference = [reference]
            label = int(probs[0] >= 0.5)
        else:
            label = max(range(classes),key=lambda k:probs[k])
        largest = max(largest,max(abs(a-b) for a,b in zip(probs,reference,strict=True)))
        ids.append(dict(id=row["id"],predicted_class=label,probabilities=probs))
    assert largest < 1e-12
    grad = run["gradient_check"]
    difference = max(abs(a-b) for a,b in zip(grad["analytic"],grad["numerical"],strict=True))
    assert difference < 1e-7
    return dict(mode=mode,training=len(split["train"]),validation=len(split["valid"]),history_rows=len(history),
                steps=run["configuration"]["steps"],next_step=[middle,middle+1],next_parameter_max_error=next_error,
                probability_max_error=largest,finite_difference_max_error=difference,baseline=run["baseline"],
                predictions=ids,model_state="parameters from run.json and history.csv, fixed full-batch gradient descent")


if __name__=="__main__":
    assert __debug__
    old=read(HERE/"math-reader-bundle.json")
    assert digest(BUNDLE)==old["sha256"]
    with TemporaryDirectory(prefix="重读检查点 ") as tmp,ZipFile(BUNDLE) as archive:
        archive.extractall(tmp)
        folder=Path(tmp)/"math-ml-v1/labs/09-classification"
        assert digest(folder/"classification.py")==old["members"]["labs/09-classification/classification.py"]
        cases=[replay(folder,m) for m in ("binary","multiclass")]
    result=dict(source=digest(BUNDLE),python=sys.version.split()[0],cases=cases)
    write(HERE/"classifier-readback.json",result)
    print([(r["mode"],r["history_rows"],r["next_parameter_max_error"],r["probability_max_error"]) for r in cases])
