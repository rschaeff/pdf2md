#!/usr/bin/env python3
"""
Parse D&D 5e monster stat blocks from marker markdown into structured JSON.

This is a proof-of-concept parser that demonstrates extracting stat blocks
from the clean markdown output that marker produces.

Usage:
    python src/parse_5e_statblock.py outputs/marker/Dragonix.../Dragonix....md --output data/monsters/
"""

import re
import json
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Any


class StatBlockParser:
    """Parse 5e stat blocks from marker markdown."""

    def __init__(self, markdown_text: str):
        self.text = markdown_text
        self.lines = markdown_text.split('\n')

    def find_stat_blocks(self) -> List[Dict[str, Any]]:
        """Find all stat blocks in the markdown."""
        stat_blocks = []
        current_block = None
        in_stat_block = False
        block_start = 0

        for i, line in enumerate(self.lines):
            # Stat blocks start with ## Monster Name followed by *Size Type, Alignment*
            if re.match(r'^##\s+[A-Z]', line) and not line.startswith('###'):
                # Check if next non-empty line is the type line
                next_line_idx = i + 1
                while next_line_idx < len(self.lines) and not self.lines[next_line_idx].strip():
                    next_line_idx += 1

                if next_line_idx < len(self.lines):
                    next_line = self.lines[next_line_idx]
                    if re.match(r'^\*[A-Z][a-z]+\s+\w+.*\*$', next_line):
                        # This is a stat block!
                        if current_block:
                            # Save previous block
                            current_block['raw_text'] = '\n'.join(self.lines[block_start:i])
                            stat_blocks.append(current_block)

                        # Start new block
                        current_block = {'start_line': i}
                        block_start = i
                        in_stat_block = True

            # End of stat block: next ## header or end of file
            elif in_stat_block and re.match(r'^##\s+[A-Z]', line) and not line.startswith('###'):
                if current_block:
                    current_block['raw_text'] = '\n'.join(self.lines[block_start:i])
                    stat_blocks.append(current_block)
                current_block = None
                in_stat_block = False

        # Don't forget the last block
        if current_block:
            current_block['raw_text'] = '\n'.join(self.lines[block_start:])
            stat_blocks.append(current_block)

        return stat_blocks

    def parse_stat_block(self, raw_text: str) -> Dict[str, Any]:
        """Parse a single stat block from its raw markdown text."""
        lines = raw_text.split('\n')
        stat_block = {}

        # Parse name (first line)
        name_match = re.match(r'^##\s+(.+?)(?:\s+<span|$)', lines[0])
        if name_match:
            stat_block['name'] = name_match.group(1).strip()

        # Parse type line (e.g., "*Large Fiend (Demon), Typically Chaotic Evil*")
        type_line = next((l for l in lines[1:5] if l.startswith('*') and l.endswith('*')), None)
        if type_line:
            type_match = re.match(r'^\*(?:([A-Z][a-z]+)\s+)?(.+?),\s*(.+?)\*$', type_line)
            if type_match:
                stat_block['size'] = type_match.group(1)
                stat_block['type'] = type_match.group(2)
                stat_block['alignment'] = type_match.group(3)

        # Parse AC, HP, Speed line
        stats_line = next((l for l in lines if l.startswith('**Armor Class**')), None)
        if stats_line:
            # AC
            ac_match = re.search(r'\*\*Armor Class\*\*\s+(\d+)(?:\s+\(([^)]+)\))?', stats_line)
            if ac_match:
                stat_block['armor_class'] = {
                    'value': int(ac_match.group(1)),
                    'source': ac_match.group(2) if ac_match.group(2) else None
                }

            # HP
            hp_match = re.search(r'\*\*Hit Points\*\*\s+(\d+)\s+\(([^)]+)\)', stats_line)
            if hp_match:
                stat_block['hit_points'] = {
                    'average': int(hp_match.group(1)),
                    'formula': hp_match.group(2)
                }

            # Speed
            speed_match = re.search(r'\*\*Speed\*\*\s+(.+?)(?:\*\*|$)', stats_line)
            if speed_match:
                stat_block['speed'] = self.parse_speed(speed_match.group(1))

        # Parse ability scores table
        stat_block['ability_scores'] = self.parse_ability_table(lines)

        # Parse saving throws
        save_line = next((l for l in lines if l.startswith('**Saving Throws**')), None)
        if save_line:
            stat_block['saving_throws'] = self.parse_saves_or_skills(save_line, '**Saving Throws**')

        # Parse skills
        skill_line = next((l for l in lines if l.startswith('**Skills**')), None)
        if skill_line:
            stat_block['skills'] = self.parse_saves_or_skills(skill_line, '**Skills**')

        # Parse damage modifiers
        for modifier_type in ['Damage Resistances', 'Damage Immunities', 'Damage Vulnerabilities']:
            line = next((l for l in lines if l.startswith(f'**{modifier_type}**')), None)
            if line:
                key = modifier_type.lower().replace(' ', '_')
                stat_block[key] = self.parse_comma_list(line, f'**{modifier_type}**')

        # Parse condition immunities
        cond_line = next((l for l in lines if l.startswith('**Condition Immunities**')), None)
        if cond_line:
            stat_block['condition_immunities'] = self.parse_comma_list(cond_line, '**Condition Immunities**')

        # Parse senses
        sense_line = next((l for l in lines if l.startswith('**Senses**')), None)
        if sense_line:
            stat_block['senses'] = self.parse_senses(sense_line)

        # Parse languages
        lang_line = next((l for l in lines if l.startswith('**Languages**')), None)
        if lang_line:
            stat_block['languages'] = self.parse_comma_list(lang_line, '**Languages**')

        # Parse CR
        cr_line = next((l for l in lines if l.startswith('**Challenge**')), None)
        if cr_line:
            stat_block['challenge_rating'] = self.parse_cr(cr_line)
            prof_match = re.search(r'\*\*Proficiency Bonus\*\*\s+\+(\d+)', cr_line)
            if prof_match:
                stat_block['proficiency_bonus'] = int(prof_match.group(1))

        # Parse traits (everything between CR and #### Actions)
        stat_block['traits'] = self.parse_traits(lines)

        # Parse actions
        stat_block['actions'] = self.parse_section_items(lines, '#### Actions', ['#### Bonus Actions', '#### Reactions', '#### Legendary Actions', '##'])

        # Parse bonus actions
        stat_block['bonus_actions'] = self.parse_section_items(lines, '#### Bonus Actions', ['#### Reactions', '#### Legendary Actions', '##'])

        # Parse reactions
        stat_block['reactions'] = self.parse_section_items(lines, '#### Reactions', ['#### Legendary Actions', '##'])

        # Parse legendary actions
        stat_block['legendary_actions'] = self.parse_legendary_actions(lines)

        return stat_block

    def parse_speed(self, speed_text: str) -> Dict[str, int]:
        """Parse speed string like '30 ft., fly 60 ft.' into dict."""
        speed = {}
        # Default walking speed (first number)
        walk_match = re.match(r'^(\d+)\s*ft\.', speed_text)
        if walk_match:
            speed['walk'] = int(walk_match.group(1))

        # Other movement types
        for move_type in ['fly', 'swim', 'climb', 'burrow']:
            pattern = rf'{move_type}\s+(\d+)\s*ft\.'
            match = re.search(pattern, speed_text)
            if match:
                speed[move_type] = int(match.group(1))

        # Check for hover
        if 'hover' in speed_text.lower():
            speed['hover'] = True

        return speed

    def parse_ability_table(self, lines: List[str]) -> Dict[str, Dict[str, int]]:
        """Parse the ability scores - both markdown table and inline formats."""
        abilities = {}
        ability_names = ['str', 'dex', 'con', 'int', 'wis', 'cha']

        # Format 1: Markdown table (look for | STR | DEX | ...)
        for i, line in enumerate(lines):
            if '| STR' in line and '| DEX' in line:
                # Values are in the next table row (skip separator)
                if i + 2 < len(lines):
                    value_line = lines[i + 2]
                    # Parse values like "| 21 (+5) | 11 (+0) | ..."
                    matches = re.findall(r'\|\s*(\d+)\s*\(([+-]?\d+)\)', value_line)
                    for j, (score, modifier) in enumerate(matches[:6]):
                        abilities[ability_names[j]] = {
                            'score': int(score),
                            'modifier': int(modifier)
                        }
                return abilities

        # Format 2: Inline format (e.g., **STR DEX CON INT WIS CHA**  18 (+4) 13 (+1) ...)
        for line in lines:
            if line.startswith('**STR DEX CON INT WIS CHA**'):
                # Extract everything after the header
                text = line.replace('**STR DEX CON INT WIS CHA**', '').strip()
                # Parse values like "18 (+4) 13 (+1) 18 (+4) ..."
                matches = re.findall(r'(\d+)\s*\(([+-]?\d+)\)', text)
                for j, (score, modifier) in enumerate(matches[:6]):
                    abilities[ability_names[j]] = {
                        'score': int(score),
                        'modifier': int(modifier)
                    }
                return abilities

        # Format 3: Inline with separated STR (e.g., *STR* **DEX CON INT WIS CHA**  10 (+0) 14 (+2) ...)
        for line in lines:
            if '*STR*' in line and '**DEX CON INT WIS CHA**' in line:
                # Extract everything after the header pattern
                text = re.sub(r'\*STR\*\s*\*\*DEX CON INT WIS CHA\*\*', '', line).strip()
                # Parse values like "10 (+0) 14 (+2) 18 (+4) ..."
                matches = re.findall(r'(\d+)\s*\(([+-]?\d+)\)', text)
                for j, (score, modifier) in enumerate(matches[:6]):
                    abilities[ability_names[j]] = {
                        'score': int(score),
                        'modifier': int(modifier)
                    }
                return abilities

        return abilities

    def parse_saves_or_skills(self, line: str, prefix: str) -> Dict[str, int]:
        """Parse saving throws or skills line."""
        result = {}
        # Remove prefix
        text = line.replace(prefix, '').strip()
        # Split by comma and parse "Dex +3, Con +8"
        for item in text.split(','):
            match = re.match(r'\s*([A-Za-z\s]+?)\s+\+(\d+)', item)
            if match:
                key = match.group(1).strip().lower().replace(' ', '_')
                result[key] = int(match.group(2))
        return result

    def parse_comma_list(self, line: str, prefix: str) -> List[str]:
        """Parse comma-separated list."""
        text = line.replace(prefix, '').strip()
        return [item.strip() for item in text.split(';')]

    def parse_senses(self, line: str) -> Dict[str, Any]:
        """Parse senses line."""
        senses = {}
        text = line.replace('**Senses**', '').strip()

        # Parse special senses with ranges
        for sense_type in ['darkvision', 'blindsight', 'tremorsense', 'truesight']:
            pattern = rf'{sense_type}\s+(\d+)\s*ft\.'
            match = re.search(pattern, text)
            if match:
                senses[sense_type] = int(match.group(1))

        # Parse passive Perception
        pp_match = re.search(r'passive Perception\s+(\d+)', text)
        if pp_match:
            senses['passive_perception'] = int(pp_match.group(1))

        return senses

    def parse_cr(self, line: str) -> Dict[str, Any]:
        """Parse challenge rating."""
        cr_match = re.search(r'\*\*Challenge\*\*\s+([\d/]+)\s+\(([0-9,]+)\s+XP\)', line)
        if cr_match:
            cr_str = cr_match.group(1)
            # Handle fractions like "1/4"
            if '/' in cr_str:
                num, denom = cr_str.split('/')
                cr_value = float(num) / float(denom)
            else:
                cr_value = float(cr_str)

            xp_str = cr_match.group(2).replace(',', '')
            return {
                'cr': cr_value,
                'xp': int(xp_str)
            }
        return {}

    def parse_traits(self, lines: List[str]) -> List[Dict[str, str]]:
        """Parse traits between CR and Actions."""
        traits = []
        in_traits = False
        current_trait = None

        for line in lines:
            # Start after CR line
            if '**Challenge**' in line:
                in_traits = True
                continue

            # Stop at Actions section
            if line.startswith('#### Actions'):
                break

            if in_traits and line.strip():
                # Trait starts with *Trait Name.*
                trait_match = re.match(r'^\*(.+?)\.\*\s+(.+)', line)
                if trait_match:
                    if current_trait:
                        traits.append(current_trait)
                    current_trait = {
                        'name': trait_match.group(1),
                        'description': trait_match.group(2)
                    }
                elif current_trait and not line.startswith('**'):
                    # Continuation of current trait
                    current_trait['description'] += ' ' + line.strip()

        if current_trait:
            traits.append(current_trait)

        return traits

    def parse_section_items(self, lines: List[str], section_header: str, stop_at: List[str]) -> List[Dict[str, str]]:
        """Parse actions, reactions, or bonus actions."""
        items = []
        in_section = False
        current_item = None

        for line in lines:
            if line.startswith(section_header):
                in_section = True
                continue

            if in_section:
                # Stop at next major section
                if any(line.startswith(stop) for stop in stop_at):
                    break

                # Action starts with *Action Name.*
                action_match = re.match(r'^\*(.+?)\.\s*(.+)', line)
                if action_match:
                    if current_item:
                        items.append(current_item)
                    current_item = {
                        'name': action_match.group(1),
                        'description': action_match.group(2).strip()
                    }
                elif current_item and line.strip() and not line.startswith('**'):
                    # Continuation
                    current_item['description'] += ' ' + line.strip()

        if current_item:
            items.append(current_item)

        return items

    def parse_legendary_actions(self, lines: List[str]) -> Optional[Dict[str, Any]]:
        """Parse legendary actions section."""
        in_section = False
        legendary = {
            'count': 3,  # Default
            'description': '',
            'actions': []
        }

        for line in lines:
            if line.startswith('#### Legendary Actions'):
                in_section = True
                continue

            if in_section:
                if line.startswith('##'):  # Next section
                    break

                # Description line
                if 'can take' in line and 'legendary action' in line:
                    count_match = re.search(r'(\d+)\s+legendary action', line)
                    if count_match:
                        legendary['count'] = int(count_match.group(1))
                    legendary['description'] = line.strip()

                # Legendary action: **Action Name (Costs 2 Actions).** Description
                action_match = re.match(r'\*\*(.+?)(?:\s+\(Costs\s+(\d+)\s+Actions?\))?\.\*\*\s+(.+)', line)
                if action_match:
                    legendary['actions'].append({
                        'name': action_match.group(1),
                        'cost': int(action_match.group(2)) if action_match.group(2) else 1,
                        'description': action_match.group(3)
                    })

        return legendary if legendary['actions'] else None


def main():
    parser = argparse.ArgumentParser(description='Parse 5e stat blocks from marker markdown')
    parser.add_argument('markdown_file', type=Path, help='Path to marker markdown output')
    parser.add_argument('--output', type=Path, help='Output directory for JSON files')
    parser.add_argument('--pretty', action='store_true', help='Pretty print JSON')

    args = parser.parse_args()

    # Read markdown
    markdown_text = args.markdown_file.read_text()

    # Parse stat blocks
    parser_obj = StatBlockParser(markdown_text)
    raw_blocks = parser_obj.find_stat_blocks()

    print(f"Found {len(raw_blocks)} potential stat blocks")

    # Parse each block
    stat_blocks = []
    for raw_block in raw_blocks:
        try:
            parsed = parser_obj.parse_stat_block(raw_block['raw_text'])
            stat_blocks.append(parsed)
            print(f"✓ Parsed: {parsed.get('name', 'Unknown')}")
        except Exception as e:
            print(f"✗ Error parsing stat block: {e}")

    # Save to files
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
        for block in stat_blocks:
            name = block.get('name', 'unknown').lower().replace(' ', '_').replace(',', '')
            output_file = args.output / f"{name}.json"
            with open(output_file, 'w') as f:
                json.dump(block, f, indent=2 if args.pretty else None)
            print(f"Saved: {output_file}")
    else:
        # Print to stdout
        print(json.dumps(stat_blocks, indent=2 if args.pretty else None))


if __name__ == '__main__':
    main()
