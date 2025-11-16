#!/usr/bin/env python3
"""
Helper script to create ground truth annotations for PDFs
"""

import json
import sys
from pathlib import Path
from typing import List, Dict
import fitz  # PyMuPDF


def create_annotation_template(pdf_path: str, pages: List[int]) -> dict:
    """
    Create a ground truth annotation template for specified pages

    Args:
        pdf_path: Path to PDF file
        pages: List of page numbers (0-indexed) to annotate

    Returns:
        Dictionary with annotation template
    """
    pdf_path = Path(pdf_path)
    doc = fitz.open(pdf_path)

    template = {
        "pdf_name": pdf_path.name,
        "total_pages": len(doc),
        "annotated_pages": pages,
        "annotations": []
    }

    for page_num in pages:
        if page_num >= len(doc):
            print(f"Warning: Page {page_num} doesn't exist (PDF has {len(doc)} pages)")
            continue

        page = doc[page_num]

        # Get basic page info
        page_annotation = {
            "page": page_num,
            "elements": [
                # Template examples - user should fill these in
                {
                    "type": "body",
                    "description": "TODO: Describe the body text on this page",
                    "expected_in_markdown": True,
                    "notes": ""
                },
                {
                    "type": "table",
                    "description": "TODO: Describe any tables (or remove if none)",
                    "caption": "TODO: Table caption if present",
                    "expected_in_markdown": True,
                    "structure": {
                        "rows": 0,  # TODO: Count rows
                        "columns": 0  # TODO: Count columns
                    },
                    "notes": ""
                },
                {
                    "type": "sidebar",
                    "description": "TODO: Describe any sidebars/callouts (or remove if none)",
                    "expected_in_markdown": True,
                    "should_be_marked": True,
                    "notes": ""
                }
            ],
            "layout": {
                "multi_column": False,  # TODO: Set to True if multi-column
                "columns": 1,
                "has_images": False,  # TODO: Update if page has images
                "has_statblocks": False,  # TTRPG-specific
                "complexity": "simple"  # simple, moderate, complex
            },
            "validation_notes": {
                "key_challenges": [],  # What makes this page hard to convert?
                "critical_elements": []  # What MUST be preserved in conversion?
            }
        }

        template["annotations"].append(page_annotation)

    doc.close()
    return template


def save_annotation_template(pdf_path: str, pages: List[int], output_dir: str = "ground_truth"):
    """Save annotation template to JSON file"""
    template = create_annotation_template(pdf_path, pages)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    pdf_name = Path(pdf_path).stem
    output_file = output_dir / f"{pdf_name}_annotations.json"

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(template, f, indent=2, ensure_ascii=False)

    print(f"Created annotation template: {output_file}")
    print(f"Please edit this file to complete the annotations for pages: {pages}")
    return str(output_file)


def extract_page_samples(pdf_path: str, pages: List[int], output_dir: str = "ground_truth/images"):
    """
    Extract sample pages as images for annotation reference

    Args:
        pdf_path: Path to PDF file
        pages: List of page numbers (0-indexed) to extract
        output_dir: Directory to save page images
    """
    from extract_pages import extract_pages_as_images

    pdf_name = Path(pdf_path).stem
    image_dir = f"{output_dir}/{pdf_name}"

    print(f"\nExtracting pages {pages} as images for reference...")
    images = extract_pages_as_images(pdf_path, image_dir, pages, dpi=150)

    print(f"\nExtracted {len(images)} page images to {image_dir}")
    print("Use these images as reference when annotating.")

    return images


def select_representative_pages(pdf_path: str, num_pages: int = 3) -> List[int]:
    """
    Suggest representative pages to annotate based on PDF analysis

    Args:
        pdf_path: Path to PDF file
        num_pages: Number of pages to select

    Returns:
        List of suggested page numbers
    """
    doc = fitz.open(pdf_path)
    total_pages = len(doc)

    # Simple heuristic: select pages from beginning, middle, and end
    if num_pages == 3:
        pages = [
            5,  # Early page (skip TOC)
            total_pages // 2,  # Middle page
            total_pages - 10  # Late page (but not very end)
        ]
    else:
        # Spread pages evenly
        step = total_pages // (num_pages + 1)
        pages = [step * (i + 1) for i in range(num_pages)]

    # Ensure pages are within bounds
    pages = [min(p, total_pages - 1) for p in pages]

    doc.close()

    print(f"\nSuggested pages to annotate for {Path(pdf_path).name}:")
    print(f"  Pages: {pages}")
    print(f"  (Total PDF pages: {total_pages})")

    return pages


def main():
    """
    Interactive tool to create ground truth annotations
    """
    if len(sys.argv) < 2:
        print("Usage: python create_ground_truth.py <pdf_path> [page_numbers]")
        print("Example: python create_ground_truth.py docs/example.pdf 5,23,47")
        print("Example: python create_ground_truth.py docs/example.pdf --suggest")
        sys.exit(1)

    pdf_path = sys.argv[1]

    if not Path(pdf_path).exists():
        print(f"Error: PDF not found: {pdf_path}")
        sys.exit(1)

    # Parse page selection
    if len(sys.argv) > 2 and sys.argv[2] == "--suggest":
        pages = select_representative_pages(pdf_path, num_pages=3)
    elif len(sys.argv) > 2:
        pages = [int(p.strip()) for p in sys.argv[2].split(',')]
    else:
        pages = select_representative_pages(pdf_path, num_pages=3)

    print(f"\nCreating ground truth annotations for: {pdf_path}")
    print(f"Pages to annotate: {pages}\n")

    # Extract page images for reference
    extract_page_samples(pdf_path, pages)

    # Create annotation template
    annotation_file = save_annotation_template(pdf_path, pages)

    print(f"\n{'='*60}")
    print("Next steps:")
    print(f"1. View extracted page images in ground_truth/images/")
    print(f"2. Edit {annotation_file} to complete annotations")
    print(f"3. For each page, describe:")
    print(f"   - What types of elements are present (body, tables, sidebars, etc.)")
    print(f"   - Layout complexity (multi-column, images, etc.)")
    print(f"   - Key challenges for conversion")
    print(f"   - Critical elements that must be preserved")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
