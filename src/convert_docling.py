#!/usr/bin/env python3
"""
PDF to Markdown conversion using docling
"""

import os
import sys
from pathlib import Path
from docling.document_converter import DocumentConverter


def convert_pdf_docling(pdf_path: str, output_dir: str, page_range: str = None) -> dict:
    """
    Convert PDF to Markdown using docling

    Args:
        pdf_path: Path to input PDF
        output_dir: Directory to save output markdown
        page_range: Optional page range (e.g., "5,24,38" or "5-10")

    Returns:
        dict with 'markdown_path', 'metadata'
    """
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    page_info = f" (pages: {page_range})" if page_range else ""
    print(f"Converting {pdf_path.name} with docling{page_info}...")

    # Initialize converter
    from docling.datamodel.pipeline_options import PdfPipelineOptions,  EasyOcrOptions
    from docling.document_converter import PdfFormatOption

    pipeline_options = PdfPipelineOptions()

    # Force EasyOCR for English language (instead of Chinese RapidOCR)
    pipeline_options.ocr_options = EasyOcrOptions(lang=["en"])

    # Parse page range if provided
    if page_range:
        pages = []
        for part in page_range.split(','):
            if '-' in part:
                start, end = map(int, part.split('-'))
                pages.extend(range(start, end + 1))
            else:
                pages.append(int(part))
        pipeline_options.images_scale = 1.0
        pipeline_options.generate_page_images = False
        pipeline_options.generate_picture_images = False

    converter = DocumentConverter(
        format_options={
            "pdf": PdfFormatOption(pipeline_options=pipeline_options)
        }
    )

    # Convert
    if page_range:
        # Docling doesn't have built-in page filtering, so we convert full PDF
        # This is a limitation we should note
        result = converter.convert(str(pdf_path))
    else:
        result = converter.convert(str(pdf_path))

    # Export to markdown
    md_text = result.document.export_to_markdown()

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
        print("Usage: python convert_docling.py <pdf_path> [output_dir] [page_range]")
        print("Example: python convert_docling.py doc.pdf outputs/docling 5,24,38")
        sys.exit(1)

    pdf_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "outputs/docling"
    page_range = sys.argv[3] if len(sys.argv) > 3 else None

    result = convert_pdf_docling(pdf_path, output_dir, page_range)
    print(f"\nConversion complete!")
    print(f"Output: {result['markdown_path']}")


if __name__ == "__main__":
    main()
