#!/usr/bin/env python3
"""
OCR stat box images from marker output and convert to markdown tables.

This script:
1. Scans markdown files for image references
2. OCRs images that look like stat boxes (contain Ferocity, Movement, etc.)
3. Parses the OCR text into structured data
4. Replaces image references with markdown tables
"""

import sys
import re
from pathlib import Path
from typing import Dict, Optional, Tuple
from PIL import Image
import pytesseract


def ocr_image(image_path: Path) -> str:
    """Extract text from image using Tesseract OCR"""
    try:
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img)
        return text
    except Exception as e:
        print(f"  ⚠️  Failed to OCR {image_path.name}: {e}")
        return ""


def parse_stat_block(text: str) -> Optional[Dict[str, str]]:
    """
    Parse OCR text into stat block dictionary.

    Expected patterns:
    - Ferocity: 2    Size: Large
    - Movement: 16   Armor: 4    HP: 64
    - WP: 15
    """
    # Common stat names in TTRPG stat blocks
    stat_names = [
        'Ferocity', 'Size', 'Movement', 'Armor', 'HP', 'WP',
        'Mov.', 'Damage Bonus', 'Skills', 'Spells', 'Abilities',
        'Typical Armor', 'Typical Weapon'
    ]

    # Check if this looks like a stat block
    text_lower = text.lower()
    if not any(stat.lower() in text_lower for stat in ['ferocity', 'movement', 'armor', 'hp']):
        return None

    stats = {}

    # Pattern: "StatName: value" or "StatName value"
    # Handle both colon and non-colon versions
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue

        # Try to find stat patterns in the line
        for stat_name in stat_names:
            # Pattern 1: "Stat: value"
            pattern1 = rf'{stat_name}\s*:\s*([^:\n]+?)(?=\s+[A-Z][a-z]+:|$)'
            match = re.search(pattern1, line, re.IGNORECASE)
            if match:
                value = match.group(1).strip()
                stats[stat_name] = value
                continue

            # Pattern 2: "Stat value" (for abbreviated forms like "Mov. 10")
            if stat_name in ['Mov.', 'HP', 'WP']:
                pattern2 = rf'{stat_name}\s+([^\s]+)'
                match = re.search(pattern2, line, re.IGNORECASE)
                if match:
                    value = match.group(1).strip()
                    stats[stat_name] = value

    return stats if stats else None


def format_stat_table(stats: Dict[str, str]) -> str:
    """Convert stat dictionary to markdown format"""
    # For simple stat blocks (Ferocity, Movement, etc.), use inline format
    if all(k in ['Ferocity', 'Size', 'Movement', 'Armor', 'HP', 'WP', 'Mov.'] for k in stats.keys()):
        # Inline format like: **Ferocity:** 2  **Size:** Large
        parts = [f"**{key}:** {value}" for key, value in stats.items()]
        return '  '.join(parts)

    # For complex stat blocks, use a table
    # (This would be for ORC-style stat blocks if they were images)
    lines = []
    for key, value in stats.items():
        lines.append(f"**{key}:** {value}")
    return '\n\n'.join(lines)


def process_markdown(md_path: Path, image_dir: Path, dry_run: bool = False) -> Tuple[int, int]:
    """
    Process markdown file to replace stat box images with OCR'd text.

    Returns:
        (images_processed, images_replaced)
    """
    print(f"\n📄 Processing {md_path.name}...")

    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Find all image references
    image_pattern = r'!\[\]\(([^)]+\.jpeg)\)'
    matches = list(re.finditer(image_pattern, content))

    print(f"   Found {len(matches)} image references")

    images_processed = 0
    images_replaced = 0
    new_content = content

    # Process in reverse order to maintain correct offsets
    for match in reversed(matches):
        image_name = match.group(1)
        image_path = image_dir / image_name

        if not image_path.exists():
            continue

        # Skip very small images (likely decorative borders)
        try:
            img = Image.open(image_path)
            width, height = img.size
            if width < 100 or height < 50:
                continue
        except Exception:
            continue

        images_processed += 1

        # OCR the image
        ocr_text = ocr_image(image_path)
        if not ocr_text:
            continue

        # Try to parse as stat block
        stats = parse_stat_block(ocr_text)
        if stats:
            print(f"  ✓ Found stat block in {image_name}: {list(stats.keys())}")

            # Convert to markdown
            markdown_stats = format_stat_table(stats)

            # Replace image reference with markdown text
            start, end = match.span()
            new_content = (
                new_content[:start] +
                f"\n\n{markdown_stats}\n\n" +
                new_content[end:]
            )
            images_replaced += 1

    if not dry_run and images_replaced > 0:
        # Write updated markdown
        output_path = md_path.parent / f"{md_path.stem}_with_stats{md_path.suffix}"
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"  💾 Saved to {output_path.name}")

    return images_processed, images_replaced


def main():
    if len(sys.argv) < 2:
        print("Usage: python ocr_stat_boxes.py <markdown_file> [--dry-run]")
        print("\nExample:")
        print("  python src/ocr_stat_boxes.py outputs/marker_single/DB_Rules_v2/DB_Rules_v2.md")
        sys.exit(1)

    md_path = Path(sys.argv[1])
    dry_run = '--dry-run' in sys.argv

    if not md_path.exists():
        print(f"❌ Error: {md_path} does not exist")
        sys.exit(1)

    # Image directory is same as markdown file directory
    image_dir = md_path.parent

    print("=" * 60)
    print("📊 TTRPG Stat Box OCR Post-Processor")
    print("=" * 60)

    if dry_run:
        print("🔍 DRY RUN MODE - No files will be modified")

    images_processed, images_replaced = process_markdown(md_path, image_dir, dry_run)

    print("\n" + "=" * 60)
    print("📈 Summary:")
    print(f"   Images scanned for stat boxes: {images_processed}")
    print(f"   Stat boxes found and replaced: {images_replaced}")

    if images_replaced > 0 and not dry_run:
        print(f"\n✅ Created new markdown file with OCR'd stat boxes")
        print(f"   Original preserved: {md_path.name}")
        print(f"   New version: {md_path.stem}_with_stats{md_path.suffix}")
    elif images_replaced > 0 and dry_run:
        print(f"\n✅ Dry run complete - run without --dry-run to apply changes")
    else:
        print(f"\n ℹ️  No stat boxes found to replace")
    print("=" * 60)


if __name__ == "__main__":
    main()
