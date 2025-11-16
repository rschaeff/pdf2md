#!/usr/bin/env python3
"""
Fix split D6/D12 tables in marker output where side-by-side tables are read as separate tables.

Common pattern in TTRPG PDFs:
- Two side-by-side D6 tables (e.g., male/female names)
- Marker reads them as two separate tables: entries 1-3, then 4-6
- Should be merged into single table with 6 entries

Example input:
  #### **D6 FIRST NAME**
  - 1 Joruna
  - 2 Tym
  - 3 Halvelda

  #### **D6 FIRST NAME**
  - 4 Garmander
  - 5 Verolun
  - 6 Lothar

Example output:
  #### **D6 FIRST NAME**
  | Roll | Name |
  |------|----------|
  | 1 | Joruna |
  | 2 | Tym |
  | 3 | Halvelda |
  | 4 | Garmander |
  | 5 | Verolun |
  | 6 | Lothar |
"""

import sys
import re
from pathlib import Path
from typing import List, Tuple, Optional


def parse_rollable_list(lines: List[str]) -> List[Tuple[int, str]]:
    """
    Parse a markdown list of rollable entries.

    Returns list of (roll_number, text) tuples
    """
    entries = []
    pattern = r'^-\s+(\d+)\s+(.+)$'

    for line in lines:
        match = re.match(pattern, line.strip())
        if match:
            roll_num = int(match.group(1))
            text = match.group(2)
            entries.append((roll_num, text))

    return entries


def detect_split_table(lines: List[str], start_idx: int) -> Optional[Tuple[int, int, str, List[Tuple[int, str]]]]:
    """
    Detect if there's a split D6/D12 table starting at start_idx.

    Returns: (first_header_idx, second_header_idx, table_name, all_entries) or None

    Pattern:
    - Header with "D6 NAME" or "D12 NAME"
    - List of 1-3 or 1-6 entries
    - Another identical header
    - List of 4-6 or 7-12 entries (continuing from first table)
    """
    if start_idx >= len(lines):
        return None

    # Look for rollable table header (D6, D12, D20, etc.)
    header_pattern = r'^#{2,4}\s+\*\*D(\d+)\s+(.+?)\*\*'
    match = re.match(header_pattern, lines[start_idx].strip())

    if not match:
        return None

    die_size = int(match.group(1))
    table_name = match.group(2).strip()
    first_header_idx = start_idx

    # Parse entries after first header
    i = start_idx + 1
    first_entries = []

    while i < len(lines):
        line = lines[i].strip()

        # Empty line or another header - end of first table
        if not line or line.startswith('#'):
            break

        # Parse entry
        entry_match = re.match(r'^-\s+(\d+)\s+(.+)$', line)
        if entry_match:
            roll_num = int(entry_match.group(1))
            text = entry_match.group(2)
            first_entries.append((roll_num, text))
            i += 1
        else:
            break

    if not first_entries:
        return None

    # Check if first table has incomplete range (suggests split table)
    first_rolls = [e[0] for e in first_entries]
    if not (min(first_rolls) == 1 and max(first_rolls) < die_size):
        return None

    # Look for second header with same table name
    # Skip whitespace
    while i < len(lines) and not lines[i].strip():
        i += 1

    if i >= len(lines):
        return None

    # Check for matching header
    second_match = re.match(header_pattern, lines[i].strip())
    if not second_match:
        return None

    second_die_size = int(second_match.group(1))
    second_table_name = second_match.group(2).strip()

    # Must match original table
    if second_die_size != die_size or second_table_name != table_name:
        return None

    second_header_idx = i
    i += 1

    # Parse second table entries
    second_entries = []
    while i < len(lines):
        line = lines[i].strip()

        if not line or line.startswith('#'):
            break

        entry_match = re.match(r'^-\s+(\d+)\s+(.+)$', line)
        if entry_match:
            roll_num = int(entry_match.group(1))
            text = entry_match.group(2)
            second_entries.append((roll_num, text))
            i += 1
        else:
            break

    if not second_entries:
        return None

    # Check if second table continues where first left off
    second_rolls = [e[0] for e in second_entries]
    expected_start = max(first_rolls) + 1

    if min(second_rolls) != expected_start:
        return None

    # Combine entries
    all_entries = first_entries + second_entries

    # Verify complete range
    all_rolls = [e[0] for e in all_entries]
    if min(all_rolls) != 1 or max(all_rolls) != die_size:
        return None

    return (first_header_idx, second_header_idx, table_name, all_entries)


def merge_split_tables(content: str) -> Tuple[str, int]:
    """
    Find and merge split D6/D12 tables in markdown.

    Returns: (updated_content, num_tables_merged)
    """
    lines = content.split('\n')
    merged_count = 0
    i = 0

    while i < len(lines):
        result = detect_split_table(lines, i)

        if result:
            first_idx, second_idx, table_name, entries = result
            merged_count += 1

            # Create merged table in markdown format
            header_level = '#' * lines[first_idx].count('#')
            merged_lines = [
                f"{header_level} **D{max(e[0] for e in entries)} {table_name}**",
                "",
                "| Roll | Entry |",
                "|------|-------|"
            ]

            for roll_num, text in entries:
                merged_lines.append(f"| {roll_num} | {text} |")

            merged_lines.append("")

            # Find end of second table
            end_idx = second_idx + 1
            while end_idx < len(lines):
                if lines[end_idx].strip() and not lines[end_idx].strip().startswith('-'):
                    break
                end_idx += 1

            # Replace both tables with merged version
            lines = lines[:first_idx] + merged_lines + lines[end_idx:]

            # Continue from after merged table
            i = first_idx + len(merged_lines)
        else:
            i += 1

    return '\n'.join(lines), merged_count


def main():
    if len(sys.argv) < 2:
        print("Usage: python fix_split_tables.py <markdown_file> [--dry-run]")
        print("\nFixes split D6/D12 tables where side-by-side tables were read separately.")
        print("\nExample:")
        print("  python src/fix_split_tables.py outputs/marker/DB_Rules_v2/DB_Rules_v2.md")
        sys.exit(1)

    md_path = Path(sys.argv[1])
    dry_run = '--dry-run' in sys.argv

    if not md_path.exists():
        print(f"❌ Error: {md_path} does not exist")
        sys.exit(1)

    print("=" * 60)
    print("📊 TTRPG Split Table Fixer")
    print("=" * 60)

    if dry_run:
        print("🔍 DRY RUN MODE - No files will be modified\n")

    print(f"📄 Processing {md_path.name}...")

    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()

    new_content, merged_count = merge_split_tables(content)

    if not dry_run and merged_count > 0:
        output_path = md_path.parent / f"{md_path.stem}_merged{md_path.suffix}"
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"  💾 Saved to {output_path.name}")

    print("\n" + "=" * 60)
    print("📈 Summary:")
    print(f"   Split tables found and merged: {merged_count}")

    if merged_count > 0 and not dry_run:
        print(f"\n✅ Created new markdown file with merged tables")
        print(f"   Original preserved: {md_path.name}")
        print(f"   New version: {md_path.stem}_merged{md_path.suffix}")
    elif merged_count > 0 and dry_run:
        print(f"\n✅ Dry run complete - run without --dry-run to apply changes")
    else:
        print(f"\n ℹ️  No split tables found to merge")
    print("=" * 60)


if __name__ == "__main__":
    main()
