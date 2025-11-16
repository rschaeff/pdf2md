#!/usr/bin/env python3
"""
PDF to Markdown conversion using pymupdf4llm
"""

import os
import sys
from pathlib import Path
import pymupdf4llm


def convert_pdf_pymupdf4llm(pdf_path: str, output_dir: str) -> dict:
    """
    Convert PDF to Markdown using pymupdf4llm

    Args:
        pdf_path: Path to input PDF
        output_dir: Directory to save output markdown

    Returns:
        dict with 'markdown_path', 'metadata'
    """
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Converting {pdf_path.name} with pymupdf4llm...")

    # Convert to markdown
    md_text = pymupdf4llm.to_markdown(str(pdf_path))

    # Save markdown
    output_path = output_dir / f"{pdf_path.stem}.md"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(md_text)

    print(f"✓ Saved to {output_path}")

    return {
        "markdown_path": str(output_path),
        "metadata": {}
    }


def main():
    if len(sys.argv) < 2:
        print("Usage: python convert_pymupdf4llm.py <pdf_path> [output_dir]")
        sys.exit(1)

    pdf_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "outputs/pymupdf4llm"

    result = convert_pdf_pymupdf4llm(pdf_path, output_dir)
    print(f"\nConversion complete!")
    print(f"Output: {result['markdown_path']}")


if __name__ == "__main__":
    main()
