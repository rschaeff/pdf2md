#!/usr/bin/env python3
"""
Run all conversion approaches on all PDFs in docs/
"""

import os
import sys
import time
from pathlib import Path
from convert_marker import convert_pdf_marker
from convert_pymupdf4llm import convert_pdf_pymupdf4llm
from convert_docling import convert_pdf_docling


def run_all_conversions():
    """Run all three conversion approaches on all PDFs"""

    # Find all PDFs
    docs_dir = Path("docs")
    pdf_files = list(docs_dir.glob("*.pdf"))

    if not pdf_files:
        print("No PDF files found in docs/")
        return

    print(f"Found {len(pdf_files)} PDFs to process")
    print("=" * 60)

    approaches = [
        ("marker", convert_pdf_marker, "outputs/marker"),
        ("pymupdf4llm", convert_pdf_pymupdf4llm, "outputs/pymupdf4llm"),
        ("docling", convert_pdf_docling, "outputs/docling"),
    ]

    results = {}

    for pdf_file in pdf_files:
        print(f"\nProcessing: {pdf_file.name}")
        print("-" * 60)
        results[pdf_file.name] = {}

        for approach_name, convert_func, output_dir in approaches:
            print(f"\n[{approach_name}]")
            try:
                start_time = time.time()
                result = convert_func(str(pdf_file), output_dir)
                elapsed = time.time() - start_time

                results[pdf_file.name][approach_name] = {
                    "success": True,
                    "output": result["markdown_path"],
                    "time_seconds": round(elapsed, 2)
                }
                print(f"  ✓ Completed in {elapsed:.2f}s")

            except Exception as e:
                results[pdf_file.name][approach_name] = {
                    "success": False,
                    "error": str(e)
                }
                print(f"  ✗ Error: {e}")

    # Print summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for pdf_name, approaches_results in results.items():
        print(f"\n{pdf_name}:")
        for approach, result in approaches_results.items():
            if result["success"]:
                print(f"  {approach}: ✓ ({result['time_seconds']}s)")
            else:
                print(f"  {approach}: ✗ {result['error']}")


if __name__ == "__main__":
    run_all_conversions()
