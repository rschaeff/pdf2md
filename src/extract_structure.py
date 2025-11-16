#!/usr/bin/env python3
"""
Structure-aware extraction for TTRPG PDFs (Dragonbane Rules)

Identifies and tags:
1. Rollable tables (D6, D8, D10, D12, D20 with numbered results)
2. Sidebars (boxed text, typically italicized or distinct formatting)
3. Main body text (narrative, rules explanations)
4. Structured lists (spell descriptions, abilities with ✦ bullets)
5. Stat blocks (monster/NPC descriptions with rollable tables)
"""

import re
import json
from pathlib import Path
from typing import List, Dict, Any
from dataclasses import dataclass, asdict

@dataclass
class ContentBlock:
    """Represents a structured content block"""
    type: str  # 'stat_block', 'rollable_table', 'spell', 'ability', 'body_text', 'sidebar'
    title: str
    content: str
    line_start: int
    line_end: int
    metadata: Dict[str, Any] = None

    def to_dict(self):
        return asdict(self)


class StructureExtractor:
    """Extract structured content from TTRPG markdown"""

    def __init__(self):
        # Patterns for different content types
        self.rollable_table_header = re.compile(r'\*\*D(\d+)\s+(ATTACK|EFFECT|RESULT|.*?)\*\*')
        self.spell_header = re.compile(r'^\*\*([A-Z\s]+)\*\*$')  # ALL CAPS spell names
        self.ability_bullet = re.compile(r'^✦\s+\*\*(.+?):\*\*\s*(.*)$')
        self.section_header = re.compile(r'^#+\s+\*\*(.+?)\*\*$')

        # Bestiary-specific patterns (monsters/creatures have these in their stat blocks)
        self.bestiary_sections = {
            'DEMON', 'GHOST', 'GIANT', 'DRAGON', 'TROLL', 'UNDEAD', 'BEAST',
            'HARPY', 'GOBLIN', 'ORC', 'SKELETON', 'ZOMBIE', 'VAMPIRE'
        }

        # Character creation sections (not stat blocks)
        self.character_sections = {
            'KIN', 'PROFESSION', 'ATTRIBUTES', 'SKILLS', 'GEAR', 'AGE', 'NAME',
            'EXPERIENCE', 'APPEARANCE', 'BARD', 'FIGHTER', 'HUNTER', 'MAGE',
            'MERCHANT', 'SCHOLAR', 'THIEF', 'WARRIOR'
        }

    def extract_structure(self, markdown_path: str) -> List[ContentBlock]:
        """Extract all structured content blocks from markdown"""

        with open(markdown_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        blocks = []
        i = 0

        while i < len(lines):
            line = lines[i].strip()

            # Check for stat block (section header followed by rollable table)
            if self.section_header.match(line):
                block = self._extract_stat_block(lines, i)
                if block:
                    blocks.append(block)
                    i = block.line_end
                    continue

            # Check for standalone rollable table
            if self.rollable_table_header.match(line):
                block = self._extract_rollable_table(lines, i)
                if block:
                    blocks.append(block)
                    i = block.line_end
                    continue

            # Check for spell or ability with ✦ bullets
            if self.spell_header.match(line) and i + 1 < len(lines) and '✦' in lines[i + 1]:
                block = self._extract_spell_or_ability(lines, i)
                if block:
                    blocks.append(block)
                    i = block.line_end
                    continue

            i += 1

        return blocks

    def _extract_stat_block(self, lines: List[str], start_idx: int) -> ContentBlock:
        """Extract a monster/creature stat block (e.g., Demon, Ghost, etc.)"""

        title_match = self.section_header.match(lines[start_idx].strip())
        if not title_match:
            return None

        title = title_match.group(1).strip()

        # Skip character creation sections - these aren't stat blocks
        if title in self.character_sections:
            return None

        # Look ahead for rollable table (confirms this is a stat block)
        has_rollable_table = False
        rollable_tables = []
        content_lines = [lines[start_idx]]
        i = start_idx + 1

        while i < len(lines):
            line = lines[i].strip()

            # Stop at next section header
            if self.section_header.match(line):
                break

            # Check for rollable table
            table_match = self.rollable_table_header.match(line)
            if table_match:
                has_rollable_table = True
                dice_size = table_match.group(1)
                table_type = table_match.group(2)
                rollable_tables.append(f"D{dice_size} {table_type}")

            content_lines.append(lines[i])
            i += 1

        # Stat blocks MUST have rollable tables (D6 ATTACK, etc.)
        if not has_rollable_table:
            return None

        return ContentBlock(
            type='stat_block',
            title=title,
            content=''.join(content_lines),
            line_start=start_idx,
            line_end=i,
            metadata={
                'rollable_tables': rollable_tables,
                'is_bestiary': title in self.bestiary_sections
            }
        )

    def _extract_rollable_table(self, lines: List[str], start_idx: int) -> ContentBlock:
        """Extract a standalone rollable table (D6 ATTACK, D10 EFFECT, etc.)"""

        header_match = self.rollable_table_header.match(lines[start_idx].strip())
        if not header_match:
            return None

        dice_size = header_match.group(1)
        table_type = header_match.group(2)
        title = f"D{dice_size} {table_type}"

        content_lines = [lines[start_idx]]
        i = start_idx + 1
        entries = []
        current_entry = None

        # Extract numbered entries (can span multiple lines)
        while i < len(lines):
            line = lines[i]
            line_stripped = line.strip()

            # Stop at next header
            if self.section_header.match(line_stripped) or self.rollable_table_header.match(line_stripped):
                break

            # Match numbered entries (1, 2-3, 1-4, etc.)
            entry_match = re.match(r'^(\d+(?:-\d+)?)\s+\*\*(.+?)[!:]?\*\*\s*(.*)', line_stripped)
            if entry_match:
                # Save previous entry if exists
                if current_entry:
                    entries.append(current_entry)

                roll_range = entry_match.group(1)
                entry_title = entry_match.group(2).strip()
                entry_text = entry_match.group(3).strip()

                current_entry = {
                    'roll': roll_range,
                    'title': entry_title,
                    'description': [entry_text] if entry_text else []
                }
            elif current_entry and line_stripped:
                # Continuation of previous entry's description
                current_entry['description'].append(line_stripped)
            elif not line_stripped and current_entry:
                # Blank line might indicate end of entry
                pass

            content_lines.append(lines[i])
            i += 1

        # Add final entry
        if current_entry:
            entries.append(current_entry)

        # Join multi-line descriptions
        for entry in entries:
            entry['description'] = ' '.join(entry['description'])

        return ContentBlock(
            type='rollable_table',
            title=title,
            content=''.join(content_lines),
            line_start=start_idx,
            line_end=i,
            metadata={
                'dice_size': int(dice_size),
                'table_type': table_type,
                'num_entries': len(entries),
                'entries': entries
            }
        )

    def _extract_spell_or_ability(self, lines: List[str], start_idx: int) -> ContentBlock:
        """Extract a spell or ability with ✦ bullet points"""

        title_match = self.spell_header.match(lines[start_idx].strip())
        if not title_match:
            return None

        title = title_match.group(1).strip()

        content_lines = [lines[start_idx]]
        i = start_idx + 1
        attributes = {}
        description_lines = []
        in_description = False

        # Extract ✦ bullet attributes and description
        while i < len(lines):
            line = lines[i]
            line_stripped = line.strip()

            # Stop at next spell/ability or section header
            if self.spell_header.match(line_stripped) or self.section_header.match(line_stripped):
                break

            # Parse ✦ attributes
            bullet_match = self.ability_bullet.match(line_stripped)
            if bullet_match:
                attr_name = bullet_match.group(1).strip()
                attr_value = bullet_match.group(2).strip()
                attributes[attr_name] = attr_value
                in_description = False
            elif attributes and line_stripped and not line_stripped.startswith('✦'):
                # Description paragraph after attributes
                in_description = True
                description_lines.append(line_stripped)
            elif in_description and not line_stripped:
                # End of current description paragraph, but keep reading
                pass

            content_lines.append(lines[i])
            i += 1

            # Stop if we hit two consecutive blank lines after description started
            if in_description and i < len(lines) - 1:
                if not lines[i].strip() and not lines[i+1].strip():
                    break

        # Determine content type based on attributes
        if any(k in attributes for k in ['Rank', 'Casting Time', 'Range', 'Prerequisite']):
            content_type = 'spell'
        elif any(k in attributes for k in ['Requirement', 'Willpower Points']):
            content_type = 'heroic_ability'
        else:
            content_type = 'ability'

        return ContentBlock(
            type=content_type,
            title=title,
            content=''.join(content_lines),
            line_start=start_idx,
            line_end=i,
            metadata={
                'attributes': attributes,
                'description': ' '.join(description_lines) if description_lines else None
            }
        )


def main():
    """Extract structure from DB_Rules_v2.md"""

    extractor = StructureExtractor()
    markdown_path = "outputs/pymupdf4llm/DB_Rules_v2.md"

    print(f"Extracting structure from {markdown_path}...")
    blocks = extractor.extract_structure(markdown_path)

    # Print summary
    type_counts = {}
    for block in blocks:
        type_counts[block.type] = type_counts.get(block.type, 0) + 1

    print(f"\nExtracted {len(blocks)} content blocks:")
    for content_type, count in sorted(type_counts.items()):
        print(f"  {content_type}: {count}")

    # Save to JSON
    output_path = "outputs/structure/DB_Rules_v2_structure.json"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump([block.to_dict() for block in blocks], f, indent=2, ensure_ascii=False)

    print(f"\nSaved structured content to: {output_path}")

    # Show examples
    print("\n" + "="*80)
    print("EXAMPLE STAT BLOCK:")
    print("="*80)
    stat_blocks = [b for b in blocks if b.type == 'stat_block']
    if stat_blocks:
        example = stat_blocks[0]
        print(f"Title: {example.title}")
        print(f"Lines: {example.line_start}-{example.line_end}")
        print(f"Rollable tables: {example.metadata.get('rollable_tables', [])}")
        print(f"Is bestiary: {example.metadata.get('is_bestiary', False)}")
        print(f"\nFirst 400 chars:\n{example.content[:400]}...")
    else:
        print("No stat blocks found")

    print("\n" + "="*80)
    print("EXAMPLE ROLLABLE TABLE:")
    print("="*80)
    rollable_tables = [b for b in blocks if b.type == 'rollable_table']
    if rollable_tables:
        example = rollable_tables[0]
        print(f"Title: {example.title}")
        print(f"Dice: D{example.metadata['dice_size']}")
        print(f"Type: {example.metadata['table_type']}")
        print(f"Entries: {example.metadata['num_entries']}")
        for entry in example.metadata['entries'][:3]:
            print(f"  {entry['roll']}: {entry['title']}")
            if entry['description']:
                desc_preview = entry['description'][:60] + "..." if len(entry['description']) > 60 else entry['description']
                print(f"      {desc_preview}")
    else:
        print("No rollable tables found")

    print("\n" + "="*80)
    print("EXAMPLE SPELL:")
    print("="*80)
    spells = [b for b in blocks if b.type == 'spell']
    if spells:
        example = spells[0]
        print(f"Title: {example.title}")
        print(f"Attributes:")
        for attr, value in list(example.metadata['attributes'].items())[:5]:
            print(f"  {attr}: {value}")
        if example.metadata.get('description'):
            desc_preview = example.metadata['description'][:100]
            print(f"\nDescription: {desc_preview}...")
    else:
        print("No spells found")

    print("\n" + "="*80)
    print("EXAMPLE HEROIC ABILITY:")
    print("="*80)
    abilities = [b for b in blocks if b.type == 'heroic_ability']
    if abilities:
        example = abilities[0]
        print(f"Title: {example.title}")
        print(f"Attributes:")
        for attr, value in example.metadata['attributes'].items():
            print(f"  {attr}: {value}")
        if example.metadata.get('description'):
            print(f"\nDescription: {example.metadata['description'][:150]}...")
    else:
        print("No heroic abilities found")


if __name__ == "__main__":
    main()
