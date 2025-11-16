# Parsing Results Summary

## Dragonix Stat Blocks (src/parse_5e_statblock.py)

**Source:** `outputs/marker/Dragonix/Dragonix.md` (192 stat blocks)
**Output:** `data/monsters/*.json` (711 KB total)

### Quality Metrics
| Field | Extraction Rate |
|-------|----------------|
| Name | 100% (192/192) |
| Size/Type | 100% (192/192) |
| AC | 100% (192/192) |
| HP | 100% (192/192) |
| Ability Scores | 100% (192/192) |
| Saving Throws | 100% (192/192) |
| Skills | 100% (192/192) |
| Actions | 98% (188/192) |
| Proficiency Bonus | 95% (183/192) |
| Legendary Actions | 44% (85/192) - correct, only legendary monsters have these |

**Overall Score: 9.5/10**

### Key Insights
- marker-pdf produces very clean, consistent stat block formatting
- Three ability score formats detected and handled:
  1. Markdown table: `| STR | DEX | CON |`
  2. Inline: `**STR DEX CON INT WIS CHA** 18 (+4) 14 (+2)...`
  3. Separated STR: `*STR* **DEX CON INT WIS CHA** 10 (+0)...`
- CR distribution: CR 1/8 to CR 15
- Parsing iterations: 67% → 97.9% → 100% after fixing inline formats

---

## VaultOfMagic Items (src/parse_5e_items.py)

**Source:** `outputs/marker/VaultOfMagic-5E/VaultOfMagic-5E.md` (11,856 lines, 996 KB)
**Output:** `data/items/*.json` (625 items, 987 KB total)

### Quality Metrics
| Field | Extraction Rate |
|-------|----------------|
| Name | 100% (625/625) |
| Type | 88.2% (551/625) |
| Category | 88.2% (551/625) |
| Rarity | 88.2% (551/625) |
| Attunement | 45.9% (287/625) - correct, most items don't require attunement |
| Description | 99.7% (623/625) |
| Properties | 3.0% (19/625) - only items with bullet lists |

**Overall Score: 7.5/10**

### Rarity Distribution
| Rarity | Count | Percentage |
|--------|-------|-----------|
| Rare | 189 | 30.2% |
| Uncommon | 167 | 26.7% |
| Common | 78 | 12.5% |
| Unknown | 74 | 11.8% |
| Very Rare | 67 | 10.7% |
| Legendary | 28 | 4.5% |
| Fabled | 22 | 3.5% |

### Category Distribution (Top 5)
| Category | Count | Percentage |
|----------|-------|-----------|
| Wondrous item | 264 | 42.2% |
| Weapon | 79 | 12.6% |
| Potion | 62 | 9.9% |
| Armor | 36 | 5.8% |
| Staff | 31 | 5.0% |

### Key Challenges
1. **Fabled items have dual structure:**
   - `# ITEM NAME (CAPS)` - lore section
   - `#### Item Name (Title Case)` - mechanics section
   - Type line appears in middle of content, not at start

2. **Inconsistent boundaries:**
   - Some items separated by `# ` headers
   - Others separated by `#### ` sub-headers
   - Last items before appendix have no clear boundary marker

3. **Type line variations:**
   - Regular: `*Armor (any medium or heavy), common*`
   - Complex attunement: `*Weapon (any sword), legendary (requires attunement by a creature of good alignment)*`
   - Fabled: `*Ring, fabled (5th-level and higher properties require attunement)*`

4. **Unknown items (74):**
   - TOC entries with markdown links: `[POTIONS & SCROLLS](#page-47-0)`
   - Chapter headers: `The Magic of Items`
   - Section markers: `[FABLED MAGIC ITEMS](#page-189-0)`

### Sample Quality

**Good extractions:**
```json
{
  "name": "Agile Armor",
  "type": "Armor (any medium or heavy)",
  "category": "Armor",
  "rarity": "common",
  "attunement": null,
  "description": "This magically enhanced armor is less bulky..."
}
```

```json
{
  "name": "Chieftain's Axe",
  "type": "Weapon (battleaxe)",
  "category": "Weapon",
  "rarity": "very rare",
  "attunement": "requires attunement",
  "description": "Furs conceal the worn runes... *Chieftain's Rally.*..."
}
```

**Issues:**
- Some HTML artifacts: `<span id="page-95-0"></span>` in names
- Description bleed on items before section breaks
- Image tags in descriptions: `![](_page_105_Picture_22.jpeg)`

---

## Comparison: Stat Blocks vs Items

| Aspect | Stat Blocks | Magic Items |
|--------|-------------|-------------|
| **Consistency** | Very high - stat blocks follow strict D&D format | Medium - items have variable layouts |
| **Structure** | Single header per monster | Mixed: some items have dual headers |
| **Type Line Position** | Immediately after header | Can appear 10-30 lines after header |
| **Boundaries** | Clear `# ` headers | Mixed `# ` and `#### ` headers |
| **Metadata Extraction** | 98-100% success | 88% success |
| **Overall Quality** | 9.5/10 | 7.5/10 |

---

## Recommendations

### For Stat Blocks
✅ **Production ready** - 100% ability score extraction, 98%+ core fields
✅ Use as-is for importing monsters into SQL database
✅ Consider LLM assistance only for rare edge cases (4 monsters with missing actions)

### For Magic Items
⚠️ **Good baseline, needs refinement:**
1. **Filter unknown items:** Add filters for TOC patterns (`[TEXT](#page-X-Y)`)
2. **LLM post-processing:** Use Claude to:
   - Extract type lines from lore-heavy items
   - Trim descriptions at natural boundaries
   - Remove HTML artifacts
3. **Manual review:** ~74 unknown items likely include legitimate items with unusual formatting
4. **Description cleanup:** Detect end-of-item markers like "This appendix..." or page spans

### marker-pdf Performance Assessment
- **Stat blocks:** Near-perfect (9.5/10) - marker is ESSENTIAL for TTRPG stat blocks
- **Magic items:** Good (7.5/10) - marker preserves structure but items have more variable layouts
- **Rollable tables:** Known issue - 1156 broken tables concatenated into single lines
- **Overall:** marker's clean markdown enables 85-90% automated extraction, remainder needs LLM assist

---

## Next Steps

1. **Add TOC/header filters** to reduce unknown items from 74 to ~20-30
2. **Optional: LLM cleanup pass** to extract remaining 11.8% unknown items
3. **Schema alignment:** Align JSON output with `schemas/5e_statblock_schema.json` for consistency
4. **SQL import:** Test importing both monsters and items into PostgreSQL
5. **Quality validation:** Run agentic validator on sample items to compare with PDF pages
