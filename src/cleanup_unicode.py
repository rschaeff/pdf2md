#!/usr/bin/env python3
"""
Clean up Unicode encoding issues in pymupdf4llm markdown output
"""

import sys
import re
from pathlib import Path


def cleanup_unicode(text: str) -> str:
    """Fix common Unicode encoding issues from pymupdf4llm"""

    # Remove soft hyphens (U+00AD)
    text = text.replace('\u00ad', '')
    text = text.replace('­', '')

    # Fix smart quotes to straight quotes
    text = text.replace('\u2018', "'")  # Left single quote
    text = text.replace('\u2019', "'")  # Right single quote
    text = text.replace('\u201c', '"')  # Left double quote
    text = text.replace('\u201d', '"')  # Right double quote

    # Fix dashes
    text = text.replace('\u2013', '-')  # En dash
    text = text.replace('\u2014', '--') # Em dash

    # Fix other common issues
    text = text.replace('\u2026', '...')  # Ellipsis
    text = text.replace('\u00a0', ' ')    # Non-breaking space

    # Remove excessive blank lines (more than 2 consecutive)
    text = re.sub(r'\n\n\n+', '\n\n', text)

    return text


def main():
    if len(sys.argv) < 2:
        print("Usage: python cleanup_unicode.py <markdown_file>")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = input_path.parent / f"{input_path.stem}_cleaned{input_path.suffix}"

    print(f"Cleaning {input_path}...")

    with open(input_path, 'r', encoding='utf-8') as f:
        text = f.read()

    cleaned = cleanup_unicode(text)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(cleaned)

    print(f"✓ Saved cleaned version to {output_path}")

    # Stats
    orig_len = len(text)
    clean_len = len(cleaned)
    print(f"  Original: {orig_len:,} chars")
    print(f"  Cleaned:  {clean_len:,} chars")
    print(f"  Removed:  {orig_len - clean_len:,} chars")


if __name__ == "__main__":
    main()
