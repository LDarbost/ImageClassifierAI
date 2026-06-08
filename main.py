"""
CelebA Attribute Splitter + Image Copier
=========================================
Reads list_attr_celeba.csv and produces:

  6 CSV files (first 750 rows each):
      young_yes.csv / young_no.csv
      eyeglasses_yes.csv / eyeglasses_no.csv
      wearing_hat_yes.csv / wearing_hat_no.csv

  6 image folders (first 750 images each, copied from img_align_celeba/):
      young_yes_images/
      young_no_images/
      eyeglasses_yes_images/
      eyeglasses_no_images/
      wearing_hat_yes_images/
      wearing_hat_no_images/

Usage
-----
    python split_celeba_attrs.py
    python split_celeba_attrs.py --input list_attr_celeba.csv --image-dir img_align_celeba
    python split_celeba_attrs.py --input file.csv --image-dir images/ --output-dir results/
    python split_celeba_attrs.py --limit 500        (change the per-folder limit)
    python split_celeba_attrs.py --no-images        (CSV files only, skip copying)
"""

import argparse
import shutil
import sys
from pathlib import Path

import pandas as pd


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

ATTRIBUTES = {
    "young":        "Young",
    "eyeglasses":   "Eyeglasses",
    "wearing_hat":  "Wearing_Hat",
}

DEFAULT_INPUT = "list_attr_celeba.csv"
DEFAULT_IMAGE_DIR = "img_align_celeba"
DEFAULT_LIMIT = 500


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_csv(path: Path) -> pd.DataFrame:
    print(f"\n[+] Loading '{path}' ...")
    df = pd.read_csv(path)
    first_col = df.columns[0]
    if first_col != "image_id":
        df = df.rename(columns={first_col: "image_id"})
    print(f"    {len(df):,} rows  |  {len(df.columns)} columns")
    return df


def validate_columns(df: pd.DataFrame, required: list) -> None:
    missing = [c for c in required if c not in df.columns]
    if missing:
        print(f"\n[ERROR] Missing columns in CSV: {missing}")
        print(f"Available columns: {list(df.columns)}")
        sys.exit(1)


def copy_images(image_ids: pd.Series, src_dir: Path, dest_dir: Path) -> tuple:
    """
    Copy images matching image_ids from src_dir into dest_dir.
    Returns (copied_count, missing_count).
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    copied = 0
    missing = 0

    for image_id in image_ids:
        src = src_dir / image_id
        if src.exists():
            shutil.copy2(src, dest_dir / image_id)
            copied += 1
        else:
            missing += 1

    return copied, missing


def split_and_save(df: pd.DataFrame, prefix: str, col: str,
                   out_dir: Path, image_src, limit: int) -> None:
    """
    Split df by col value (1 = yes, -1 = no), take first `limit` rows,
    save CSVs, and optionally copy matching images.
    """
    yes_df = df[df[col] == 1].head(limit).copy()
    no_df = df[df[col] == -1].head(limit).copy()

    for label, subset in [("yes", yes_df), ("no", no_df)]:
        csv_name = f"{prefix}_{label}.csv"
        csv_path = out_dir / csv_name
        subset.to_csv(csv_path, index=False)

        msg = f"  {csv_name:<30}  {len(subset):>4} rows"

        if image_src is not None:
            img_dir = out_dir / f"{prefix}_{label}_images"
            copied, missing = copy_images(
                subset["image_id"], image_src, img_dir)
            msg += f"  |  images copied: {copied:,}"
            if missing:
                msg += f"  (NOT FOUND: {missing:,})"

        print(msg)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Split CelebA CSV by attribute and copy first N images per folder."
    )
    parser.add_argument(
        "--input", "-i",
        default=DEFAULT_INPUT,
        help=f"Path to list_attr_celeba.csv  (default: {DEFAULT_INPUT})",
    )
    parser.add_argument(
        "--image-dir", "-d",
        default=DEFAULT_IMAGE_DIR,
        help=f"Folder containing CelebA images  (default: {DEFAULT_IMAGE_DIR})",
    )
    parser.add_argument(
        "--output-dir", "-o",
        default=".",
        help="Directory to write all outputs  (default: current directory)",
    )
    parser.add_argument(
        "--limit", "-n",
        type=int,
        default=DEFAULT_LIMIT,
        help=f"Max images per folder  (default: {DEFAULT_LIMIT})",
    )
    parser.add_argument(
        "--no-images",
        action="store_true",
        help="Skip image copying — produce CSV files only",
    )
    return parser.parse_args()


def clear_previous_outputs(out_dir: Path) -> None:
    """
    Delete previous CSVs and image folders in output directory.
    """
    for prefix in ATTRIBUTES.keys():
        for label in ["yes", "no"]:
            csv_file = out_dir / f"{prefix}_{label}.csv"
            img_dir = out_dir / f"{prefix}_{label}_images"

            if csv_file.exists():
                csv_file.unlink()

            if img_dir.exists() and img_dir.is_dir():
                shutil.rmtree(img_dir)


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    out_dir = Path(args.output_dir)
    image_dir = Path(args.image_dir)
    limit = args.limit

    # ---- Validate input CSV ----
    if not input_path.exists():
        print(f"[ERROR] CSV not found: '{input_path}'")
        sys.exit(1)

    # ---- Validate image directory ----
    image_src = None
    if not args.no_images:
        if image_dir.exists() and image_dir.is_dir():
            total_imgs = len(list(image_dir.iterdir()))
            print(
                f"[+] Image folder: '{image_dir}'  ({total_imgs:,} files detected)")
            image_src = image_dir
        else:
            print(f"[ERROR] Image folder not found: '{image_dir}'")
            print(f"        Check the path or use --no-images to skip image copying.")
            sys.exit(1)

    # ---- Prepare output directory ----
    out_dir.mkdir(parents=True, exist_ok=True)
    clear_previous_outputs(out_dir)

    # ---- Load & validate CSV ----
    df = load_csv(input_path)
    validate_columns(df, list(ATTRIBUTES.values()))

    # ---- Split, save CSVs, copy images ----
    print(
        f"\n[+] Processing → output: '{out_dir}/'  (limit: {limit} per folder)")
    print(f"  {'File':<30}  {'Rows':>4}   Images")
    print("  " + "-" * 58)

    for prefix, col in ATTRIBUTES.items():
        split_and_save(df, prefix, col, out_dir, image_src, limit)

    print(f"\n[✓] Complete!")
    print(f"    6 CSV files  ({limit} rows each) written to '{out_dir}/'")
    if image_src:
        print(
            f"    6 image folders ({limit} images each) written to '{out_dir}/'")


if __name__ == "__main__":
    main()
