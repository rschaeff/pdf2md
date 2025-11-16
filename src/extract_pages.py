#!/usr/bin/env python3
"""
Extract PDF pages as images for validation
"""

import sys
from pathlib import Path
import fitz  # PyMuPDF


def extract_pages_as_images(pdf_path: str, output_dir: str, pages: list = None, dpi: int = 150):
    """
    Extract PDF pages as PNG images

    Args:
        pdf_path: Path to PDF file
        output_dir: Directory to save images
        pages: List of page numbers (0-indexed), or None for all pages
        dpi: Resolution for image extraction

    Returns:
        List of saved image paths
    """
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(pdf_path)
    saved_images = []

    # Determine which pages to extract
    if pages is None:
        pages = range(len(doc))

    for page_num in pages:
        if page_num >= len(doc):
            print(f"Warning: Page {page_num} doesn't exist (PDF has {len(doc)} pages)")
            continue

        page = doc[page_num]

        # Render page to image
        zoom = dpi / 72  # Convert DPI to zoom factor
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)

        # Save as PNG
        output_path = output_dir / f"{pdf_path.stem}_page_{page_num:03d}.png"
        pix.save(output_path)
        saved_images.append(str(output_path))
        print(f"✓ Saved page {page_num} to {output_path}")

    doc.close()
    print(f"\nExtracted {len(saved_images)} pages")
    return saved_images


def main():
    if len(sys.argv) < 2:
        print("Usage: python extract_pages.py <pdf_path> [page_numbers]")
        print("Example: python extract_pages.py docs/example.pdf 5,10,15")
        sys.exit(1)

    pdf_path = sys.argv[1]
    output_dir = f"ground_truth/images/{Path(pdf_path).stem}"

    # Parse page numbers if provided
    pages = None
    if len(sys.argv) > 2:
        pages = [int(p.strip()) for p in sys.argv[2].split(',')]

    extract_pages_as_images(pdf_path, output_dir, pages)


if __name__ == "__main__":
    main()
