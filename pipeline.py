import json
import os
import platform
import sys
from hashlib import sha256
from pathlib import Path

import joblib
import mlflow
import sklearn

from model import evaluate, features, passed

version = os.getenv("MODEL_VERSION", "v2")
folder = Path("work") / version
report = folder / "report.csv"
info = folder / "run.json"
mlflow.set_tracking_uri(Path("mlruns").resolve().as_uri())
mlflow.set_experiment("practice")


def prepare():
    folder.mkdir(parents=True, exist_ok=True)
    files = ["train.csv", "eval.csv", "model.py", "pipeline.py", "requirements.txt"]
    hashes = {f: sha256(Path(f).read_bytes()).hexdigest() for f in files}
    info.write_text(json.dumps(hashes))


def run_eval():
    tags = json.loads(info.read_text())
    tags["commit"] = os.environ["GIT_COMMIT"]
    model, cases, score = evaluate(version)
    cases.to_csv(report, index=False)
    joblib.dump(model, folder / "model.joblib")
    with mlflow.start_run(run_name=version, tags=tags) as run:
        mlflow.log_params(dict(version=version, features=features[version], C=1,
                               seed=42, python=platform.python_version(), sklearn=sklearn.__version__))
        mlflow.log_metric("accuracy", score)
        mlflow.log_artifact(str(report))
        mlflow.log_artifact("requirements.txt")
        mlflow.sklearn.log_model(model, "model", pip_requirements=["scikit-learn==1.7.2"])
        result = dict(run=run.info.run_id, accuracy=score, passed=bool(passed(cases, score)))
        info.write_text(json.dumps(result))
        print(result)


def validate():
    result = json.loads(info.read_text())
    if not result["passed"]:
        sys.exit("Выпуск заблокирован")
    result["validated"] = True
    info.write_text(json.dumps(result))


def publish():
    result = json.loads(info.read_text())
    if not result.get("validated"):
        sys.exit("Нет успешной проверки")
    run = result["run"]
    registered = mlflow.register_model(f"runs:/{run}/model", "practice")
    print(run, registered.version)
    (folder / "model.joblib").replace(f"{version}.joblib")


steps = {"prepare": prepare, "evaluate": run_eval, "validate": validate, "publish": publish}

if __name__ == "__main__":
    if len(sys.argv) > 1:
        steps[sys.argv[1]]()
    else:
        for step in steps.values():
            step()
