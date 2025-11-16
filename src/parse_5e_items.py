#!/usr/bin/env python3
"""
Parse 5e magic items from marker-pdf output into structured JSON.

Usage:
    python src/parse_5e_items.py outputs/marker/VaultOfMagic-5E/VaultOfMagic-5E.md
"""

import re
import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional


class MagicItemParser:
    def __init__(self, markdown_path: str):
        self.markdown_path = Path(markdown_path)
        with open(self.markdown_path, 'r', encoding='utf-8') as f:
            self.lines = f.readlines()

    def find_items(self) -> List[Dict[str, Any]]:
        """Find all magic item blocks in the markdown."""
        items = []
        current_item_lines = []
        current_item_name = None
        in_item = False

        for i, line in enumerate(self.lines):
            # Look for item headers (# Item Name)
            # But skip table of contents and major section headers
            if line.startswith('# ') and not line.startswith('## '):
                # Check if this looks like an item name (not "Chapter X" or "Table of Contents")
                potential_name = line[2:].strip()

                # Skip common non-item headers
                if any(skip in potential_name.lower() for skip in [
                    'chapter', 'table of contents', 'introduction', 'appendix',
                    'credits', 'contents', 'foreword', 'preface'
                ]):
                    continue

                # Skip rollable tables and broken tables
                # - Lines with "TABLE" in all caps
                # - Lines containing dice notation (d100, d20, etc.)
                # - Lines that are too long to be item names (>100 chars)
                if ('TABLE' in potential_name or
                    re.search(r'\bd\d+\b', potential_name) or
                    len(potential_name) > 100):
                    continue

                # If we were already in an item, save it
                if in_item and current_item_lines:
                    item = self.parse_item(current_item_name, current_item_lines)
                    if item:
                        items.append(item)

                # Start new item
                current_item_name = potential_name
                current_item_lines = []
                in_item = True

            elif in_item:
                # Stop at next # header (new item)
                if line.startswith('# ') and not line.startswith('## '):
                    continue
                # Also stop at #### sub-headers (often separate items)
                if line.startswith('#### '):
                    # This might be a new item, save current and skip
                    if current_item_lines:
                        item = self.parse_item(current_item_name, current_item_lines)
                        if item:
                            items.append(item)
                    current_item_lines = []
                    in_item = False
                    continue
                # Collect lines for this item
                current_item_lines.append(line)

        # Don't forget the last item
        if in_item and current_item_lines:
            item = self.parse_item(current_item_name, current_item_lines)
            if item:
                items.append(item)

        return items

    def parse_item(self, name: str, lines: List[str]) -> Optional[Dict[str, Any]]:
        """Parse a single magic item from its lines."""
        item = {
            'name': name,
            'type': None,
            'category': None,
            'rarity': None,
            'attunement': None,
            'description': [],
            'properties': []
        }

        # Parse type line (e.g., "*Armor (any medium or heavy), common*")
        # This is usually the first non-empty line
        type_info = self.parse_type_line(lines)
        if type_info:
            item.update(type_info)

        # Parse description (everything else)
        description = self.parse_description(lines)
        item['description'] = description

        # Extract properties if any
        properties = self.extract_properties(lines)
        if properties:
            item['properties'] = properties

        return item

    def parse_type_line(self, lines: List[str]) -> Optional[Dict[str, Any]]:
        """
        Parse the type line, e.g.:
        - *Armor (any medium or heavy), common*
        - *Wondrous item, rare (requires attunement)*
        - *Weapon (any sword), legendary (requires attunement by a creature of good alignment)*
        - *Ring, fabled (5th-level and higher properties require attunement)*
        """
        # Look for italic lines with item type and rarity
        # Updated to include "fabled" rarity for scaling items
        type_pattern = re.compile(
            r'\*([^,]+),\s*(common|uncommon|rare|very rare|legendary|artifact|fabled)'
            r'(\s*\([^)]*attunement[^)]*\))?\*',
            re.IGNORECASE
        )

        # Check more lines for fabled items (they often have lore before the type line)
        for line in lines[:30]:
            match = type_pattern.search(line)
            if match:
                item_type = match.group(1).strip()
                rarity = match.group(2).strip().lower()
                attunement = match.group(3).strip() if match.group(3) else None

                # Parse category from type (e.g., "Armor (any medium or heavy)" -> category="Armor")
                category = item_type.split('(')[0].strip() if '(' in item_type else item_type

                return {
                    'type': item_type,
                    'category': category,
                    'rarity': rarity,
                    'attunement': attunement.replace('(', '').replace(')', '') if attunement else None
                }

        return None

    def parse_description(self, lines: List[str]) -> str:
        """Extract the item description, skipping the type line."""
        description_lines = []
        skip_first_italic = True

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Skip the first italic line (type line)
            if skip_first_italic and line.startswith('*') and line.endswith('*'):
                skip_first_italic = False
                continue

            # Skip headers and table markers
            if line.startswith('#') or line.startswith('|') or line.startswith('---'):
                continue

            description_lines.append(line)

        return ' '.join(description_lines)

    def extract_properties(self, lines: List[str]) -> List[str]:
        """Extract special properties if listed (e.g., bullet points)."""
        properties = []

        for line in lines:
            line = line.strip()
            # Look for bullet points or numbered lists
            if line.startswith('- ') or line.startswith('* ') or re.match(r'^\d+\.', line):
                # Clean up markdown
                prop = re.sub(r'^[-*]\s*', '', line)
                prop = re.sub(r'^\d+\.\s*', '', prop)
                properties.append(prop)

        return properties


def main():
    if len(sys.argv) < 2:
        print("Usage: python src/parse_5e_items.py <markdown_file>")
        sys.exit(1)

    markdown_path = sys.argv[1]
    output_dir = Path('data/items')
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Parsing magic items from {markdown_path}")
    parser = MagicItemParser(markdown_path)
    items = parser.find_items()

    print(f"\nFound {len(items)} magic items")

    # Save each item as separate JSON file
    for item in items:
        # Create safe filename
        safe_name = re.sub(r'[^a-z0-9]+', '_', item['name'].lower())
        safe_name = safe_name.strip('_')
        # Truncate if too long (max 200 chars to be safe)
        if len(safe_name) > 200:
            safe_name = safe_name[:200]
        output_path = output_dir / f"{safe_name}.json"

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(item, f, indent=2)

    # Also save all items in one file
    all_items_path = output_dir / 'all_items.json'
    with open(all_items_path, 'w', encoding='utf-8') as f:
        json.dump(items, f, indent=2)

    print(f"Saved {len(items)} items to {output_dir}/")

    # Quality report
    print("\n=== Quality Report ===")

    # Count items with each field populated
    has_type = sum(1 for item in items if item.get('type'))
    has_category = sum(1 for item in items if item.get('category'))
    has_rarity = sum(1 for item in items if item.get('rarity'))
    has_attunement = sum(1 for item in items if item.get('attunement'))
    has_description = sum(1 for item in items if item.get('description'))
    has_properties = sum(1 for item in items if item.get('properties'))

    total = len(items)
    print(f"Name:         {total}/{total} (100.0%)")
    print(f"Type:         {has_type}/{total} ({100*has_type/total:.1f}%)")
    print(f"Category:     {has_category}/{total} ({100*has_category/total:.1f}%)")
    print(f"Rarity:       {has_rarity}/{total} ({100*has_rarity/total:.1f}%)")
    print(f"Attunement:   {has_attunement}/{total} ({100*has_attunement/total:.1f}%)")
    print(f"Description:  {has_description}/{total} ({100*has_description/total:.1f}%)")
    print(f"Properties:   {has_properties}/{total} ({100*has_properties/total:.1f}%)")

    # Rarity distribution
    print("\n=== Rarity Distribution ===")
    rarity_counts = {}
    for item in items:
        rarity = item.get('rarity') or 'unknown'
        rarity_counts[rarity] = rarity_counts.get(rarity, 0) + 1

    for rarity in sorted(rarity_counts.keys()):
        count = rarity_counts[rarity]
        print(f"{rarity:15} {count:4} ({100*count/total:.1f}%)")

    # Category distribution
    print("\n=== Category Distribution (Top 10) ===")
    category_counts = {}
    for item in items:
        category = item.get('category') or 'unknown'
        category_counts[category] = category_counts.get(category, 0) + 1

    sorted_categories = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
    for category, count in sorted_categories[:10]:
        print(f"{category:20} {count:4} ({100*count/total:.1f}%)")

    # Show a few sample items
    print("\n=== Sample Items ===")
    for i, item in enumerate(items[:3]):
        print(f"\n{i+1}. {item['name']}")
        if item.get('type'):
            print(f"   Type: {item['type']}")
        if item.get('rarity'):
            print(f"   Rarity: {item['rarity']}")
        if item.get('attunement'):
            print(f"   Attunement: {item['attunement']}")
        desc = item.get('description', '')
        if desc:
            print(f"   Description: {desc[:100]}...")


if __name__ == '__main__':
    main()
