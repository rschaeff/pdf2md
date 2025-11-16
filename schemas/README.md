# D&D 5e Stat Block Schemas

Structured data schemas for extracting and storing 5e monster stat blocks from TTRPG PDFs.

## Files

### Schemas
- **`5e_statblock_schema.json`** - JSON Schema (draft-07) defining the complete structure
- **`5e_statblock_schema.sql`** - PostgreSQL schema (normalized + JSONB hybrid)
- **`SCHEMA_COMPARISON.md`** - Detailed comparison of JSON vs SQL approaches

### Examples
- **`../examples/abyssal_chimera_example.json`** - Complete Abyssal Chimera stat block in JSON format
- **`../examples/ideal_demon_statblock.md`** - Hand-crafted ideal markdown format (Dragonbane)
- **`../examples/llm_transformed_demon.md`** - LLM-enhanced version with semantic improvements

### Parser
- **`../src/parse_5e_statblock.py`** - Proof-of-concept parser (marker markdown → JSON)

## Quick Start

### 1. Parse stat blocks from marker markdown

```bash
python src/parse_5e_statblock.py \
  outputs/marker/Dragonix_Deadly_Denizens_Volume_I_v1.03/Dragonix_Deadly_Denizens_Volume_I_v1.03.md \
  --output data/monsters/ \
  --pretty
```

### 2. Validate against JSON schema

```python
import json
import jsonschema

# Load schema
with open('schemas/5e_statblock_schema.json') as f:
    schema = json.load(f)

# Load monster
with open('data/monsters/abyssal_chimera.json') as f:
    monster = json.load(f)

# Validate
jsonschema.validate(monster, schema)
print("✓ Valid stat block!")
```

### 3. Import to PostgreSQL (optional)

```bash
# Create database and tables
createdb dnd5e_monsters
psql dnd5e_monsters < schemas/5e_statblock_schema.sql

# Import JSON files (custom script needed)
python src/import_to_postgres.py data/monsters/*.json
```

## Schema Design Decisions

### JSON Schema
- **Flexible** - Easy to add new fields without migrations
- **Hierarchical** - Mirrors stat block structure naturally
- **Portable** - Works with any programming language
- **LLM-friendly** - Easy for Claude/GPT to parse and validate

### SQL Schema
- **Queryable** - Complex filters (CR, type, abilities)
- **Normalized** - Efficient storage, no duplication
- **JSONB hybrid** - Variable structures (speed, spells) as JSONB
- **Full-text search** - Built-in tsvector for descriptions

### Recommended Approach

**Phase 1:** Parse marker markdown → JSON
- Use regex + LLM assistance for extraction
- Store as flat files (`data/monsters/*.json`)
- Easy to version control and review
- Quick iteration on parsing logic

**Phase 2:** Validate and refine
- Use JSON schema validation
- Manual QA on sample monsters
- Fix edge cases in parser

**Phase 3:** Optional SQL import
- Import validated JSON to PostgreSQL
- Build web app, search tools, analytics
- Keep JSON as source of truth

## Stat Block Structure

### Core Fields (Always Present)
- Name
- Size, Type, Alignment
- Armor Class (value + source)
- Hit Points (average + formula)
- Speed (walk, fly, swim, climb, burrow)
- Ability Scores (STR, DEX, CON, INT, WIS, CHA with modifiers)
- Challenge Rating + XP
- Proficiency Bonus

### Optional Fields
- Saving Throws (only proficient saves)
- Skills (only trained skills)
- Damage Resistances/Immunities/Vulnerabilities
- Condition Immunities
- Senses (darkvision, blindsight, tremorsense, truesight, passive Perception)
- Languages

### Abilities
- **Traits** - Passive abilities (Magic Resistance, Pack Tactics, etc.)
- **Actions** - Standard actions (Multiattack, Bite, Breath Weapon, etc.)
- **Bonus Actions** - Rarely used in monsters
- **Reactions** - Defensive abilities (Parry, Counterspell, etc.)
- **Legendary Actions** - Only for legendary creatures (count + individual actions with costs)
- **Lair Actions** - Only for creatures with lairs
- **Regional Effects** - Rare, for powerful creatures affecting the region

### Complex Fields

**Actions structure:**
```json
{
  "name": "Bite",
  "description": "Melee Weapon Attack: +8 to hit...",
  "attack_type": "melee_weapon",
  "to_hit": 8,
  "reach": 5,
  "damage": [
    {"average": 12, "formula": "2d6+5", "type": "piercing"}
  ]
}
```

**Spellcasting:**
```json
{
  "ability": "cha",
  "save_dc": 19,
  "spell_attack": 11,
  "components_required": ["V", "S"],
  "spells": {
    "at_will": ["detect magic", "charm person"],
    "3_per_day": ["dispel magic", "mirror image"],
    "1_per_day": ["cloudkill"]
  }
}
```

## Parser Implementation Status

**Current parser (`parse_5e_statblock.py`):**
- ✅ Name, type, size, alignment
- ✅ AC, HP, Speed
- ✅ Ability scores table
- ✅ Saving throws, skills
- ✅ Damage modifiers, condition immunities
- ✅ Senses, languages
- ✅ CR, proficiency bonus
- ✅ Traits
- ✅ Actions, bonus actions, reactions
- ✅ Legendary actions
- ⚠️ Lair actions (partial - needs testing)
- ❌ Spellcasting (complex, needs special handling)
- ❌ Structured attack parsing (to_hit, damage extracted but not parsed)

**Next steps:**
1. Test parser on full Dragonix dataset
2. Add spellcasting parser
3. Parse attack details (to_hit, damage dice, save DC)
4. Add LLM fallback for edge cases
5. Validate all parsed monsters against JSON schema

## Example Queries

### JSON (using jq)
```bash
# All CR 8+ demons
jq 'select(.challenge_rating.cr >= 8 and .type | contains("Demon"))' data/monsters/*.json

# Monsters with fly speed > 60
jq 'select(.speed.fly and .speed.fly > 60)' data/monsters/*.json

# Count legendary actions per monster
jq '{name: .name, legendary_count: (.legendary_actions.actions | length)}' data/monsters/*.json
```

### SQL
```sql
-- Average HP by CR tier
SELECT
  CASE
    WHEN cr < 5 THEN '0-4'
    WHEN cr < 11 THEN '5-10'
    WHEN cr < 17 THEN '11-16'
    ELSE '17+'
  END as cr_tier,
  AVG(hp_average) as avg_hp,
  COUNT(*) as count
FROM monsters
GROUP BY cr_tier;

-- Most common damage immunities
SELECT damage_type, COUNT(*) as count
FROM monster_damage_modifiers
WHERE modifier_type = 'immunity'
GROUP BY damage_type
ORDER BY count DESC;

-- Legendary creatures with lairs
SELECT m.name, m.cr, m.type
FROM monsters m
WHERE EXISTS (SELECT 1 FROM monster_legendary_actions WHERE monster_id = m.id)
  AND EXISTS (SELECT 1 FROM monster_lair_actions WHERE monster_id = m.id);
```

## License

These schemas are designed for personal/educational use. Monster stat block data remains copyright of their respective publishers (Wizards of the Coast, Free League, etc.).
