"""Command line front end for the training pipeline.

    python -m preprocessing.synthetic --root datasets/fixtures
    python -m preprocessing.pipeline  --root datasets/fixtures
    python -m training                --data datasets/fixtures/processed/features.npz
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

from preprocessing.augment import AugmentConfig
from training.model import KINDS, ModelConfig
from training.train import TrainConfig, TrainError, train


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m training",
        description="Train and export the movement classifier.",
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("datasets/fixtures/processed/features.npz"),
        help="features.npz written by preprocessing.pipeline",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("models") / "movement_classifier",
        help="bundle output directory",
    )
    parser.add_argument("--version", default="movement-classifier-0.1.0")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--kind", choices=KINDS, default="hist_gradient_boosting")
    parser.add_argument("--max-iter", type=int, default=300)
    parser.add_argument("--learning-rate", type=float, default=0.08)
    parser.add_argument("--no-early-stopping", action="store_true")
    parser.add_argument("--threshold", type=float, default=0.0)
    parser.add_argument(
        "--tune-threshold",
        action="store_true",
        help="search the validation split for a coverage-limited confidence cut-off",
    )
    parser.add_argument("--min-coverage", type=float, default=0.80)
    parser.add_argument(
        "--augment",
        type=int,
        default=0,
        metavar="N",
        help="generate N augmented copies of each training sequence",
    )
    parser.add_argument("--notes", default="")
    parser.add_argument(
        "--skip-export", action="store_true", help="fit and report only"
    )
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    config = TrainConfig(
        data_path=args.data,
        output_dir=args.out,
        model=ModelConfig(
            kind=args.kind,
            seed=args.seed,
            max_iter=args.max_iter,
            learning_rate=args.learning_rate,
            early_stopping=not args.no_early_stopping,
        ),
        model_version=args.version,
        seed=args.seed,
        confidence_threshold=args.threshold,
        tune_threshold=args.tune_threshold,
        min_coverage=args.min_coverage,
        augment=AugmentConfig(copies=args.augment, seed=args.seed) if args.augment else None,
        notes=args.notes,
        skip_export=args.skip_export,
    )

    try:
        report = train(config)
    except (TrainError, FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report.as_dict(), indent=2))
    else:
        print(report.summary())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
