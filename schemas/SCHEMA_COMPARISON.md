# D&D 5e Stat Block Schema Comparison

## Overview

Two approaches for structuring 5e monster stat blocks extracted from PDFs:

1. **JSON Schema** - Document-oriented, flexible
2. **SQL Schema** - Relational, queryable, hybrid normalized + JSONB

## JSON Schema Approach

**File:** `5e_statblock_schema.json`

### Pros
- ✅ **Natural structure** - Mirrors the hierarchical nature of stat blocks
- ✅ **Flexible** - Easy to add new fields without schema migrations
- ✅ **Portable** - Easy to share, version control, use with any programming language
- ✅ **No joins** - All data for a monster in one document
- ✅ **Simple parsing** - Markdown → JSON is straightforward
- ✅ **LLM-friendly** - Claude/GPT can easily work with JSON for extraction/validation

### Cons
- ❌ **No relational queries** - Can't easily query "all CR 8 demons with fire immunity"
- ❌ **Duplication** - Spell names, damage types repeated across monsters
- ❌ **No referential integrity** - Can't enforce relationships
- ❌ **Harder aggregations** - Statistics across all monsters requires loading everything

### Best For
- Quick prototyping and iteration
- Small to medium datasets (<10,000 monsters)
- Export/import between systems
- LLM-assisted parsing and validation
- API responses
- Version control and diffing changes

### Storage Options
- **Flat files** - One JSON file per monster (simplest)
- **MongoDB** - Document database with indexing and queries
- **PostgreSQL JSONB** - Best of both worlds (see hybrid approach below)

## SQL Schema Approach

**File:** `5e_statblock_schema.sql`

### Pros
- ✅ **Powerful queries** - Complex filters across multiple dimensions
- ✅ **Referential integrity** - Enforces valid relationships
- ✅ **Efficient storage** - Normalize repeated data (damage types, spells)
- ✅ **Aggregations** - Easy to compute statistics (average HP by CR, etc.)
- ✅ **Full-text search** - Built-in tsvector for searching descriptions
- ✅ **ACID transactions** - Data consistency guarantees
- ✅ **Indexes** - Fast lookups on any field

### Cons
- ❌ **Complex queries** - Joining 10+ tables to reconstruct a full stat block
- ❌ **Schema rigidity** - Migrations required for new fields
- ❌ **Parsing complexity** - Markdown → SQL requires careful normalization
- ❌ **Impedance mismatch** - Application objects don't map cleanly to tables

### Best For
- Large datasets (10,000+ monsters)
- Complex querying needs (web apps, search engines)
- Multiple users/applications accessing the same data
- Data integrity is critical
- Analytics and reporting

### Hybrid Approach (Recommended)

The SQL schema uses **PostgreSQL with JSONB** columns for:
- `speed` - Variable movement types
- `senses` - Variable special senses
- `damage` in actions - Multiple damage types per attack
- `spells` in spellcasting - Complex nested spell lists

**Advantages:**
- Keep core queryable fields (CR, size, type, AC, HP) as columns
- Store complex/variable structures as JSONB
- Get both SQL querying AND document flexibility
- Use GIN indexes on JSONB for fast queries
- Can query inside JSONB: `WHERE senses->>'darkvision' IS NOT NULL`

## Example Queries

### JSON (using jq or application code)
```bash
# Find all CR 8 demons
jq 'select(.challenge_rating.cr == 8 and .type | contains("Demon"))' monsters/*.json

# Get all fire-immune monsters
jq 'select(.damage_immunities | contains(["fire"]))' monsters/*.json
```

### SQL (PostgreSQL)
```sql
-- Find all CR 8 demons
SELECT * FROM monsters WHERE cr = 8 AND type LIKE '%Demon%';

-- Get all fire-immune monsters
SELECT DISTINCT m.* FROM monsters m
JOIN monster_damage_modifiers mdm ON m.id = mdm.monster_id
WHERE mdm.modifier_type = 'immunity' AND mdm.damage_type LIKE '%fire%';

-- Average HP by CR
SELECT cr, AVG(hp_average) as avg_hp, COUNT(*) as count
FROM monsters
GROUP BY cr
ORDER BY cr;

-- Monsters with legendary actions and lair actions
SELECT m.name, m.cr, COUNT(DISTINCT mla.id) as legendary_count, COUNT(DISTINCT la.id) as lair_count
FROM monsters m
JOIN monster_legendary_actions mla ON m.id = mla.monster_id
JOIN monster_lair_actions la ON m.id = la.monster_id
GROUP BY m.id, m.name, m.cr;

-- Full text search
SELECT name, type, cr FROM monsters
WHERE search_vector @@ to_tsquery('english', 'chimera & fire');

-- Query inside JSONB
SELECT name, speed->>'fly' as fly_speed
FROM monsters
WHERE speed ? 'fly' AND (speed->>'fly')::int > 50;
```

## Parsing Strategy

### Phase 1: Markdown → JSON
1. Use regex + LLM to extract stat block sections from marker markdown
2. Parse structured fields (AC, HP, ability scores table)
3. Extract free-text sections (traits, actions, legendary actions)
4. Validate against JSON schema
5. Save as individual JSON files

### Phase 2: JSON → SQL (Optional)
1. Read validated JSON files
2. Insert into `monsters` table (core stats)
3. Insert related records (skills, traits, actions, etc.)
4. Use transactions for atomicity

## Recommended Workflow

1. **Start with JSON**
   - Parse marker markdown → JSON using LLM assistance
   - Store as flat files in `data/monsters/`
   - Easy to version control and review
   - Quick iteration on parsing logic

2. **Validate and refine**
   - Use JSON schema validation
   - Manual QA on sample monsters
   - Fix parsing edge cases

3. **Migrate to SQL when needed**
   - Once you have 100+ monsters
   - When you need complex queries
   - When building a web app or API
   - Import validated JSON into PostgreSQL

4. **Hybrid storage**
   - Keep authoritative JSON files (source of truth)
   - Populate SQL database from JSON (derived data)
   - Re-import on schema changes

## Implementation Complexity

| Task | JSON | SQL |
|------|------|-----|
| Initial parsing | ⭐⭐ Easy | ⭐⭐⭐ Medium |
| Storage setup | ⭐ Trivial | ⭐⭐⭐ Complex |
| Basic queries | ⭐⭐ Medium | ⭐ Easy |
| Complex queries | ⭐⭐⭐⭐ Very Hard | ⭐⭐ Easy |
| Schema changes | ⭐ Trivial | ⭐⭐⭐⭐ Hard |
| Sharing data | ⭐ Trivial | ⭐⭐⭐ Medium |
| Version control | ⭐ Trivial | ⭐⭐⭐⭐ Hard |

## Recommendation

**For this project (TTRPG PDF extraction):**

1. **Parse to JSON first** - Use LLM to extract stat blocks from marker markdown into JSON
2. **Validate** - Use JSON schema to ensure completeness
3. **Store as files** - Keep one JSON file per monster for easy review
4. **Optional SQL import** - If you build tools that need querying, import to PostgreSQL

**Why JSON first:**
- Easier to validate LLM extraction quality
- Easy to version control and review diffs
- Flexible as we discover edge cases in PDFs
- Can always migrate to SQL later
- Marker already handles the hard part (PDF → clean markdown)

**When to add SQL:**
- You have 500+ monsters
- You're building a web app (search, filters, random encounters)
- You need analytics (average AC by CR tier, etc.)
- Multiple tools/apps need to access the data
