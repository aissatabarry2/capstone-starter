"""Entraîne un petit classifieur scikit-learn et trace le run dans MLflow."""

import argparse
import json
from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split

DATA_PATH = Path("data/train.csv")
METRICS_PATH = Path("ml/metrics.json")


def load_data():
    """Charge data/train.csv ; le génère (iris, déterministe) s'il est absent."""
    if not DATA_PATH.exists():
        DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
        load_iris(as_frame=True).frame.to_csv(DATA_PATH, index=False)
    frame = pd.read_csv(DATA_PATH)
    return frame.drop(columns=["target"]), frame["target"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-name", default="run")
    parser.add_argument("--n-estimators", type=int, default=100)
    parser.add_argument("--max-depth", type=int, default=None)
    args = parser.parse_args()

    features, target = load_data()
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=42, stratify=target
    )
    ## mlflow.set_tracking_uri("http://127.0.0.1:5000")
    mlflow.set_experiment("capstone-iris")
    with mlflow.start_run(run_name=args.run_name):
        params = {
            "n_estimators": args.n_estimators,
            "max_depth": args.max_depth,
            "random_state": 42,
        }
        mlflow.log_params(params)
        model = RandomForestClassifier(**params).fit(x_train, y_train)
        predictions = model.predict(x_test)
        metrics = {
            "accuracy": accuracy_score(y_test, predictions),
            "f1_macro": f1_score(y_test, predictions, average="macro"),
        }
        mlflow.log_metrics(metrics)
        mlflow.sklearn.log_model(
            model,
            name="model",
            serialization_format="skops",
            skops_trusted_types=["sklearn.tree._tree.Tree"],
        )
    METRICS_PATH.write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics))


if __name__ == "__main__":
    main()