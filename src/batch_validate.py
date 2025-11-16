#!/usr/bin/env python3
"""
Batch validator to compare multiple PDF conversion approaches
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, List
from agentic_validator import AgenticValidator


def load_ground_truth_annotations(pdf_name: str, ground_truth_dir: str = "ground_truth") -> dict:
    """Load ground truth annotations for a PDF"""
    ground_truth_dir = Path(ground_truth_dir)

    # Try to find the annotation file
    annotation_files = list(ground_truth_dir.glob(f"{pdf_name}*_annotations.json"))

    if not annotation_files:
        return None

    with open(annotation_files[0], 'r', encoding='utf-8') as f:
        return json.load(f)


def extract_page_markdown(markdown_path: str, page_number: int) -> str:
    """
    Extract markdown for a specific page

    This is a simple heuristic - looks for page breaks or returns full text
    In practice, conversion tools might output page markers
    """
    with open(markdown_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Try to detect page boundaries
    # Many converters insert page break markers
    if f"<!-- Page {page_number} -->" in content:
        # Extract content between page markers
        start_marker = f"<!-- Page {page_number} -->"
        end_marker = f"<!-- Page {page_number + 1} -->"

        start_idx = content.find(start_marker)
        end_idx = content.find(end_marker)

        if start_idx != -1:
            if end_idx != -1:
                return content[start_idx:end_idx]
            else:
                return content[start_idx:]

    # If no page markers, return full content
    # (This means we're validating the whole document, which is fine for initial testing)
    return content


def batch_validate_approach(
    pdf_name: str,
    approach: str,
    validator: AgenticValidator,
    output_dir: str = "outputs",
    ground_truth_dir: str = "ground_truth"
) -> dict:
    """
    Validate all annotated pages for a single approach

    Args:
        pdf_name: Name of PDF (without extension)
        approach: Conversion approach name (marker, pymupdf4llm, docling)
        validator: AgenticValidator instance
        output_dir: Directory containing conversion outputs
        ground_truth_dir: Directory containing ground truth annotations and images

    Returns:
        Aggregated validation results
    """

    # Load ground truth
    ground_truth = load_ground_truth_annotations(pdf_name, ground_truth_dir)

    if not ground_truth:
        print(f"Warning: No ground truth annotations found for {pdf_name}")
        return {"error": "No ground truth annotations"}

    # Find the markdown output
    markdown_path = Path(output_dir) / approach / f"{pdf_name}.md"

    if not markdown_path.exists():
        print(f"Warning: No markdown output found at {markdown_path}")
        return {"error": f"Markdown output not found: {markdown_path}"}

    # Prepare page validations
    page_validations = []

    for annotation in ground_truth.get('annotations', []):
        page_num = annotation['page']

        # Find the page image
        image_dir = Path(ground_truth_dir) / "images" / pdf_name
        image_path = image_dir / f"{pdf_name}_page_{page_num:03d}.png"

        if not image_path.exists():
            print(f"Warning: Page image not found: {image_path}")
            continue

        # Extract markdown for this page
        page_markdown = extract_page_markdown(str(markdown_path), page_num)

        page_validations.append({
            'pdf_image_path': str(image_path),
            'markdown_text': page_markdown,
            'ground_truth': annotation,
            'page_number': page_num
        })

    if not page_validations:
        return {"error": "No pages to validate"}

    # Run validation
    print(f"\nValidating {approach} for {pdf_name}...")
    print(f"  Pages to validate: {[pv['page_number'] for pv in page_validations]}")

    results = validator.validate_multiple_pages(page_validations)

    return results


def batch_validate_all(
    pdf_names: List[str],
    approaches: List[str],
    output_dir: str = "outputs",
    ground_truth_dir: str = "ground_truth",
    results_dir: str = "benchmarks"
) -> Dict[str, Dict[str, dict]]:
    """
    Validate all approaches for all PDFs

    Returns:
        Dict mapping pdf_name -> approach -> validation results
    """

    validator = AgenticValidator()

    all_results = {}

    for pdf_name in pdf_names:
        print(f"\n{'='*60}")
        print(f"Processing: {pdf_name}")
        print(f"{'='*60}")

        pdf_results = {}

        for approach in approaches:
            result = batch_validate_approach(
                pdf_name=pdf_name,
                approach=approach,
                validator=validator,
                output_dir=output_dir,
                ground_truth_dir=ground_truth_dir
            )

            pdf_results[approach] = result

            # Save individual result
            results_dir_path = Path(results_dir)
            results_dir_path.mkdir(parents=True, exist_ok=True)

            result_file = results_dir_path / f"{pdf_name}_{approach}_validation.json"
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2)

            print(f"  Saved: {result_file}")

        all_results[pdf_name] = pdf_results

    # Generate comparison report
    print(f"\n{'='*60}")
    print("Generating comparison report...")
    print(f"{'='*60}")

    for pdf_name, pdf_results in all_results.items():
        # Filter out error results
        valid_results = {k: v for k, v in pdf_results.items() if 'error' not in v}

        if valid_results:
            report = validator.generate_comparison_report(valid_results)

            report_file = Path(results_dir) / f"{pdf_name}_comparison.md"
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(report)

            print(f"  Report: {report_file}")

    return all_results


def main():
    """Run batch validation"""

    # Detect available PDFs from ground truth
    ground_truth_dir = Path("ground_truth")
    annotation_files = list(ground_truth_dir.glob("*_annotations.json"))

    if not annotation_files:
        print("Error: No ground truth annotation files found")
        sys.exit(1)

    # Extract PDF names
    pdf_names = []
    for annot_file in annotation_files:
        # Remove "_annotations.json" suffix
        pdf_name = annot_file.stem.replace("_annotations", "")
        pdf_names.append(pdf_name)

    print(f"Found {len(pdf_names)} PDFs with annotations:")
    for pdf_name in pdf_names:
        print(f"  - {pdf_name}")

    # Detect available approaches
    output_dir = Path("outputs")
    available_approaches = []

    for approach in ["marker", "pymupdf4llm", "docling"]:
        approach_dir = output_dir / approach
        if approach_dir.exists() and list(approach_dir.glob("*.md")):
            available_approaches.append(approach)

    if not available_approaches:
        print("\nError: No conversion outputs found in outputs/")
        print("Please run conversions first using:")
        print("  python src/run_all_conversions.py")
        sys.exit(1)

    print(f"\nAvailable approaches: {available_approaches}")

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("\nError: ANTHROPIC_API_KEY environment variable not set")
        sys.exit(1)

    # Run batch validation
    print(f"\n{'='*60}")
    print("Starting batch validation...")
    print(f"{'='*60}\n")

    results = batch_validate_all(
        pdf_names=pdf_names,
        approaches=available_approaches
    )

    print(f"\n{'='*60}")
    print("Batch validation complete!")
    print(f"{'='*60}")
    print(f"\nResults saved to: benchmarks/")
    print(f"Check the comparison reports: benchmarks/*_comparison.md")


if __name__ == "__main__":
    main()
