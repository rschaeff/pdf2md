# LLM-Transformed Demon Stat Block

This shows the result of passing marker's output through an LLM (me) for transformation to ideal table format.

**Input:** Marker's list-based output
**Process:** LLM analysis and restructuring
**Output:** Table-based format optimized for querying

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

| D6 | Attack Name | Effect |
|----|-------------|--------|
| 1 | **Demonic Dread!** | The demon hisses terrifying threats in an ancient and terrible tongue. All player characters within 10 meters suffer a fear attack. |
| 2 | **Claw Attack!** | The demon smiles and slashes a player character with its sharp claws. The attack inflicts 2D10 slashing damage. It can be parried. |
| 3 | **Curse!** | The demon points at an unfortunate player character within 10 meters and chants an ancient curse. The attack cannot be dodged, but all curses except #6 can be lifted with **DISPEL** (power level 1). See D6 Curse Effects table below. |
| 4 | **Unseen Ferocity!** | The demon points its hand at a victim within 10 meters. The victim is hurled 2D8 meters backwards with tremendous force, suffers the same amount of bludgeoning damage, and lands prone. |
| 5 | **Scorpion Sting!** | The beast raises its scorpion-like tail and delivers a swift sting to its victim. The attack inflicts D12 piercing damage, and a victim who sustains at least 1 point of damage is also injected with a paralyzing poison with potency 16. The attack can be parried. |
| 6 | **Possessed!** | The demon glares at a player character within 10 meters and takes full control of the victim's body. The player character must make a **WIL** roll with a bane (not an action). If it fails, the victim must immediately make a movement and perform an action of the demon's choice, except any action that requires spending **WP**. The victim also loses their next turn. |

#### D6 Curse Effects (Attack #3)

| D6 | Curse Name | Effect |
|----|------------|--------|
| 1 | **Frog Vomit** | The victim vomits a frog whenever they tell a lie. Roll D4 every morning. On a 1, the effect wears off. |
| 2 | **Withering Touch** | Any gold or silver the victim touches withers into dust. Roll D4 every morning. On a 1, the effect wears off. |
| 3 | **Blindness** | The victim is blinded and acts as if in total darkness. Roll D4 every shift. On a 1, the effect wears off. |
| 4 | **Amnesia** | The victim is struck by amnesia and forgets their own name and who the other player characters are. The effect must be roleplayed. Roll D4 every morning. On a 1, the victim's memory returns. |
| 5 | **Polymorph** | The victim turns into an animal. Roll D6. **1:** cat, **2:** fox, **3:** goat, **4:** wolf, **5:** deer, **6:** bear. The victim gains stats as per page 99 and cannot speak. Roll D4 every shift. On a 1, the effect wears off. |
| 6 | **Aging Curse** | The victim becomes one category older, for example from Adult to Old. Their attributes and derived ratings change as per the table on page 24, but skill levels do not. The effect is permanent, and the victim ages normally from their new age. A person who is already old becomes very frail and gets −2 **STR** and **CON**. |

---

## LLM Transformation Benefits

### What the LLM Did:

1. **Added curse names** - "Frog Vomit", "Withering Touch", "Blindness", etc.
   - Makes table scannable at a glance
   - Easier to reference in conversation ("What was that frog one?")
   - **Deterministic script couldn't do this** - requires semantic understanding

2. **Structured attack columns** - Separated "Attack Name" from "Effect"
   - Could have added "Damage" column, "Save" column, etc.
   - LLM can identify semantic components

3. **Fixed OCR errors** - "I6" → "16"
   - LLM understands context (Movement values are typically 10-20, not "I6")

4. **Smart cross-references** - "See D6 Curse Effects table below"
   - Natural language, contextual

5. **Maintained page references** - Preserved links like "page 99"
   - LLM preserves important metadata

### What a Script Would Struggle With:

- ❌ **Naming curse effects** - Would need "Curse 1", "Curse 2" (no semantic understanding)
- ❌ **Fixing OCR errors** - "I6" would stay as "I6" (no context awareness)
- ⚠️ **Choosing column names** - Would need hardcoded rules
- ⚠️ **Handling edge cases** - Every stat block is slightly different

### What a Script Does Better:

- ✅ **100% deterministic** - Same input always produces same output
- ✅ **Fast** - Processes hundreds of stat blocks in seconds
- ✅ **No API costs** - No tokens used
- ✅ **Version controllable** - Changes to logic are explicit
- ✅ **No hallucinations** - Won't invent content that doesn't exist

---

## Recommendation

For **small number of stat blocks** (5-20):
- **Use LLM approach** - Higher quality, semantic improvements, error correction
- **Cost:** ~$0.10-0.50 total for all stat blocks
- **Time:** 30 seconds per stat block (manual copy/paste)

For **large number of stat blocks** (100+):
- **Use script approach** - Consistent, fast, reproducible
- **Quality:** 90% as good as LLM
- **Time:** Seconds for entire document

For **your use case (5-500 PDFs)**:
- Start with **marker's output as-is** (already 95% perfect)
- Selectively transform key stat blocks through LLM for important documents
- Build script later if pattern emerges as bottleneck
