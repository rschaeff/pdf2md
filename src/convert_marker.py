#!/usr/bin/env python3
"""
PDF to Markdown conversion using marker-pdf
"""

import os
import sys
from pathlib import Path
from marker.convert import convert_single_pdf
from marker.models import load_all_models


def convert_pdf_marker(pdf_path: str, output_dir: str) -> dict:
    """
    Convert PDF to Markdown using marker-pdf

    Args:
        pdf_path: Path to input PDF
        output_dir: Directory to save output markdown

    Returns:
        dict with 'markdown_path', 'images', 'metadata'
    """
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading marker models...")
    models = load_all_models()

    print(f"Converting {pdf_path.name}...")
    full_text, images, metadata = convert_single_pdf(
        str(pdf_path),
        models,
        max_pages=None
    )

    # Save markdown
    output_path = output_dir / f"{pdf_path.stem}.md"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(full_text)

    print(f"✓ Saved to {output_path}")

    return {
        "markdown_path": str(output_path),
        "images": images,
        "metadata": metadata
    }


def main():
    if len(sys.argv) < 2:
        print("Usage: python convert_marker.py <pdf_path> [output_dir]")
        sys.exit(1)

    pdf_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "outputs/marker"

    result = convert_pdf_marker(pdf_path, output_dir)
    print(f"\nConversion complete!")
    print(f"Output: {result['markdown_path']}")


if __name__ == "__main__":
    main()
