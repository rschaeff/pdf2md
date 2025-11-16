#!/usr/bin/env python3
"""
Benchmarking framework for comparing PDF to Markdown conversion approaches
"""

import os
import sys
import json
import time
from pathlib import Path
from typing import Dict, List
import re


class StructuralValidator:
    """Non-token based structural validation of markdown output"""

    @staticmethod
    def validate_markdown_syntax(md_text: str) -> dict:
        """Check if markdown is well-formed"""
        issues = []

        # Check for malformed tables
        table_lines = [line for line in md_text.split('\n') if '|' in line]
        if table_lines:
            # Check column consistency
            for i, line in enumerate(table_lines):
                cols = len([c for c in line.split('|') if c.strip()])
                if i == 0:
                    expected_cols = cols
                elif cols != expected_cols:
                    issues.append(f"Table line {i}: inconsistent columns ({cols} vs {expected_cols})")

        return {
            "valid": len(issues) == 0,
            "issues": issues
        }

    @staticmethod
    def count_elements(md_text: str) -> dict:
        """Count different markdown elements"""
        lines = md_text.split('\n')

        # Count tables
        table_count = len([line for line in lines if line.strip().startswith('|') and '---' in line])

        # Count headings
        heading_count = len([line for line in lines if re.match(r'^#{1,6}\s', line)])

        # Count lists
        bullet_list_items = len([line for line in lines if re.match(r'^\s*[-*+]\s', line)])
        numbered_list_items = len([line for line in lines if re.match(r'^\s*\d+\.\s', line)])

        # Count code blocks
        code_blocks = len(re.findall(r'```', md_text)) // 2

        # Estimate references (lines that look like citations)
        reference_lines = len([line for line in lines if re.match(r'^\[\d+\]|\d+\.\s+[A-Z].*\(\d{4}\)', line)])

        return {
            "tables": table_count,
            "headings": heading_count,
            "bullet_lists": bullet_list_items,
            "numbered_lists": numbered_list_items,
            "code_blocks": code_blocks,
            "potential_references": reference_lines,
            "total_lines": len(lines),
            "total_chars": len(md_text)
        }

    @staticmethod
    def calculate_layout_metrics(md_text: str, expected_pages: int = None) -> dict:
        """Calculate layout-related metrics"""
        lines = md_text.split('\n')
        non_empty_lines = [line for line in lines if line.strip()]

        # Text density
        chars_per_line = len(md_text) / len(lines) if lines else 0

        # Estimate pages (rough heuristic: ~50 lines per page)
        estimated_pages = len(non_empty_lines) / 50

        return {
            "chars_per_line": round(chars_per_line, 2),
            "estimated_pages": round(estimated_pages, 1),
            "non_empty_lines": len(non_empty_lines)
        }


class Benchmarker:
    """Compare multiple conversion approaches"""

    def __init__(self):
        self.structural_validator = StructuralValidator()

    def benchmark_file(self, markdown_path: str) -> dict:
        """Run automated benchmarks on a single markdown file"""
        with open(markdown_path, 'r', encoding='utf-8') as f:
            md_text = f.read()

        # Run structural validation
        syntax = self.structural_validator.validate_markdown_syntax(md_text)
        elements = self.structural_validator.count_elements(md_text)
        layout = self.structural_validator.calculate_layout_metrics(md_text)

        return {
            "file": markdown_path,
            "syntax_validation": syntax,
            "element_counts": elements,
            "layout_metrics": layout
        }

    def compare_approaches(self, pdf_name: str) -> dict:
        """Compare all approaches for a given PDF"""
        results = {}

        approaches = ["marker", "pymupdf4llm", "docling"]
        for approach in approaches:
            md_path = f"outputs/{approach}/{pdf_name}.md"
            if Path(md_path).exists():
                results[approach] = self.benchmark_file(md_path)

        return results


def main():
    """Run benchmarks"""
    benchmarker = Benchmarker()

    # Example: benchmark a specific file
    if len(sys.argv) > 1:
        result = benchmarker.benchmark_file(sys.argv[1])
        print(json.dumps(result, indent=2))
    else:
        print("Usage: python benchmark.py <markdown_file>")
        print("  or: implement full benchmark comparison")


if __name__ == "__main__":
    main()
