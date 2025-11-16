# Example: Ideal TTRPG Stat Block Formatting

This shows how I would ideally structure a TTRPG stat block in markdown for maximum usability, searchability, and LLM-friendliness.

---

## DEMON

Demons are mysterious and terrifying creatures from the grim world beyond. Like dragons, they are sprung from ancient magic, and they are driven by the same insatiable, arrogant hunger for power that also burns in the hearts of dragons. They view dragons as mortal enemies and despise all other creatures as lesser and essentially insignificant forms of life. They have a destructive effect on the structures of the world and seek to destroy all that is fixed – from social relationships, peace treaties, and friendships, to nations, civilizations, and cosmic laws.

Demons come in all shapes and sizes, but their appearance is always frightening. The stats below are only an example.

### Stats

| Stat | Value |
|------|-------|
| **Ferocity** | 2 |
| **Size** | Large |
| **Movement** | 16 |
| **Armor** | 4 |
| **HP** | 64 |

### Monster Attacks

#### D6 Attack Table

| D6 | Attack | Description |
|----|--------|-------------|
| 1 | **Demonic Dread!** | The demon hisses terrifying threats in an ancient and terrible tongue. All player characters within 10 meters suffer a fear attack. |
| 2 | **Claw Attack!** | The demon smiles and slashes a player character with its sharp claws. The attack inflicts 2D10 slashing damage. It can be parried. |
| 3 | **Curse!** | The demon points at an unfortunate player character within 10 meters and chants an ancient curse. The attack cannot be dodged, but all curses except #6 can be lifted with **DISPEL** (power level 1). See curse table below. |
| 4 | **Unseen Ferocity!** | The demon points its hand at a victim within 10 meters. The victim is hurled 2D8 meters backwards with tremendous force, suffers the same amount of bludgeoning damage, and lands prone. |
| 5 | **Scorpion Sting!** | The beast raises its scorpion-like tail and delivers a swift sting to its victim. The attack inflicts D12 piercing damage, and a victim who sustains at least 1 point of damage is also injected with a paralyzing poison with potency 16. The attack can be parried. |
| 6 | **Possessed!** | The demon glares at a player character within 10 meters and takes full control of the victim's body. The player character must make a **WIL** roll with a bane (not an action). If it fails, the victim must immediately make a movement and perform an action of the demon's choice, except any action that requires spending **WP**. The victim also loses their next turn. |

#### D6 Curse Effects (for Attack #3)

| D6 | Curse Effect |
|----|--------------|
| 1 | **Frog Vomit** - The victim vomits a frog whenever they tell a lie. Roll D4 every morning. On a 1, the effect wears off. |
| 2 | **Withering Touch** - Any gold or silver the victim touches withers into dust. Roll D4 every morning. On a 1, the effect wears off. |
| 3 | **Blindness** - The victim is blinded and acts as if in total darkness. Roll D4 every shift. On a 1, the effect wears off. |
| 4 | **Amnesia** - The victim is struck by amnesia and forgets their own name and who the other player characters are. The effect must be roleplayed. Roll D4 every morning. On a 1, the victim's memory returns. |
| 5 | **Polymorph** - The victim turns into an animal. Roll D6. **1:** cat, **2:** fox, **3:** goat, **4:** wolf, **5:** deer, **6:** bear. The victim gains stats as per page 99 and cannot speak. Roll D4 every shift. On a 1, the effect wears off. |
| 6 | **Aging** - The victim becomes one category older, for example from Adult to Old. Their attributes and derived ratings change as per the table on page 24, but skill levels do not. The effect is permanent, and the victim ages normally from their new age. A person who is already old becomes very frail and gets −2 **STR** and **CON**. |

---

## Design Rationale

### Why This Structure Works

1. **Stats as Table**
   - Searchable: Can grep for specific stats
   - Sortable: Could extract and compare across stat blocks
   - Clean: No inline formatting noise
   - LLM-friendly: Clear structure for extraction

2. **Attacks as Table**
   - Each attack is a discrete row
   - Easy to reference: "What's attack #3?"
   - Filterable: Could extract just attack names or just descriptions
   - Structured data: Can programmatically parse into JSON/database

3. **Nested Content**
   - Curse sub-table kept in the parent attack's description cell
   - Uses `<br>` for line breaks within table cells
   - Maintains hierarchy without breaking table structure
   - Preserves the "roll within a roll" relationship

4. **Consistent Formatting**
   - All attacks at same hierarchy level (table rows)
   - Bold for attack names
   - Inline bold for game mechanics (**WIL**, **HP**, etc.)
   - Page references preserved

### Comparison to Marker's Output

**Marker's approach (list-based):**
```markdown
- 1 **Demonic Dread!** Description...
- 2 **Claw Attack!** Description...
- 3 **Curse!** Description...
  - 1 **The victim vomits...**
  - 2 **Any gold or silver...**
```

**Advantages of marker's approach:**
- ✅ Natural markdown
- ✅ Perfect nested indentation
- ✅ Easy to read in plain text

**Advantages of table approach:**
- ✅ Queryable and filterable
- ✅ Can extract into structured data (JSON, CSV, database)
- ✅ Better for LLM extraction tasks
- ✅ Consistent row-based structure

**Trade-off:** Tables are slightly harder to read in plain markdown but much better for programmatic use. For an LLM context window or database application, tables win.

### What pymupdf4llm Did Wrong

```markdown
3 Curse! The demon points... Roll D6:
1 The victim vomits a frog...
2 Any gold or silver...
```

**Critical failures:**
- ❌ No indentation - impossible to tell these are nested
- ❌ No list markers - just bare numbers
- ❌ No structure - can't parse programmatically
- ❌ Ambiguous hierarchy - are these attacks 1-6 or sub-items?

This is why pymupdf4llm is fundamentally unsuitable for TTRPG documents.
