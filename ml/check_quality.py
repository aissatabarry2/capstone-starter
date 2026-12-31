"""Échoue si la qualité du modèle est sous le seuil."""

import argparse
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-accuracy", type=float, default=0.90)
    parser.add_argument("--metrics", default="ml/metrics.json")
    args = parser.parse_args()

    accuracy = json.loads(Path(args.metrics).read_text())["accuracy"]
    print(f"accuracy = {accuracy:.3f} (seuil : {args.min_accuracy:.2f})")
    if accuracy < args.min_accuracy:
        print("ECHEC : qualité insuffisante, le modèle ne peut pas être promu.")
        sys.exit(1)
    print("OK : seuil de qualité respecté.")


if __name__ == "__main__":
    main()