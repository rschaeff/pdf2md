# PDF to Markdown Converter

Convert complex PDFs to clean, searchable Markdown optimized for LLM context windows and structured data extraction.

**The Challenge:** PDFs lack semantic structure - a "table" is just text at coordinates, not a data structure. This project tests PDF conversion tools on deliberately challenging documents to understand which layouts each tool can reliably decompose.

## Test Domains

We test on two challenging PDF types:

1. **TTRPG PDFs**: Stat blocks, nested D6/D12 tables, sidebars, multi-column layouts
2. **Scientific Papers**: Citations, equations, figures, references, author affiliations

Different tools excel at different document types. See [CLAUDE.md](CLAUDE.md) for comprehensive benchmarks.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Convert complex layouts (TTRPGs, dense scientific papers)
marker_single docs/example.pdf --output_dir outputs/marker

# Convert simple layouts (published journal papers)
python src/convert_pymupdf4llm.py docs/example.pdf outputs/pymupdf4llm
```

## Tool Selection by Domain

### TTRPGs: Use marker-pdf

**Why:** Only tool that preserves nested structure and doesn't skip content

```bash
marker_single docs/dragonbane.pdf --output_dir outputs/marker
```

**Results on 116-page TTRPG PDF:**
- ✅ 100% content extraction (no missing sections)
- ✅ Perfect nested D6/D12 table indentation
- ✅ All sidebars/callouts preserved
- ⏱️ ~30 minutes processing time

**pymupdf4llm catastrophic failures:**
- ❌ Entire sections missing (ORC stat block completely absent)
- ❌ Nested tables flattened (zero indentation)
- ❌ All sidebars lost
- ❌ D12 table: 1/12 entries vs marker's 12/12

**Conclusion:** 179x speed advantage is irrelevant when critical content is lost.

### Scientific Papers: Both Tools Work

**Published papers (PLoS, Annual Reviews, Nature):**
- **pymupdf4llm**: Fast (<10 sec), excellent quality for simple layouts
- **marker-pdf**: Slower (2-4 min/page), better for complex figures/tables

```bash
# Fast: PLoS, simple single-column papers
python src/convert_pymupdf4llm.py docs/paper.pdf outputs/pymupdf4llm

# Thorough: Annual Reviews, complex multi-panel figures
marker_single docs/paper.pdf --output_dir outputs/marker
```

**Citation Quality:**
- PLoS (pymupdf4llm): `[1–4]`, `[2,6]` - perfect
- Annual Reviews (marker): `[1, 2]` with italicized journals - perfect
- bioRxiv preprints: Both show Paperpile artifacts (draft tool pollution, not converter's fault)

## Project Structure

```
pdf2md/
├── docs/                          # Sample PDFs (gitignored)
├── outputs/                       # Conversion outputs
│   ├── marker/                   # marker-pdf outputs
│   ├── pymupdf4llm/              # pymupdf4llm outputs
│   └── test_papers/              # Scientific paper conversions
├── data/                          # Extracted structured data (JSON)
│   ├── monsters/                 # 192 D&D 5e monster stat blocks
│   └── items/                    # 625 D&D 5e magic items
├── benchmarks/                    # Validation results
├── src/                          # Conversion and validation scripts
│   ├── convert_marker.py         # marker-pdf wrapper
│   ├── convert_pymupdf4llm.py    # pymupdf4llm wrapper
│   ├── parse_5e_statblock.py     # Extract monsters from markdown (9.5/10 quality)
│   ├── parse_5e_items.py         # Extract items from markdown (7.5/10 quality)
│   ├── agentic_validator.py      # Claude vision-based validator
│   └── batch_validate.py         # Batch validation runner
├── schemas/                       # JSON/SQL schemas for structured data
└── CLAUDE.md                      # Complete documentation
```

## Structured Data Extraction (Phase 2)

After converting to markdown, we built regex parsers to extract structured JSON:

```bash
# Extract D&D 5e monster stat blocks
python src/parse_5e_statblock.py outputs/marker/Dragonix/Dragonix.md
# Creates data/monsters/*.json (192 monsters, 9.5/10 quality)

# Extract D&D 5e magic items
python src/parse_5e_items.py outputs/marker/VaultOfMagic-5E/VaultOfMagic-5E.md
# Creates data/items/*.json (625 items, 7.5/10 quality)
```

**Key Insight:** marker's markdown is clean enough for high-quality automated extraction using simple regex patterns.

## Performance at Scale

| PDF Count | Pages | pymupdf4llm | marker |
|-----------|-------|-------------|--------|
| 1 PDF | 116 | <10 sec | ~30 min |
| 10 PDFs | 1,160 | <2 min | ~5 hours |
| 100 PDFs | 11,600 | <15 min | ~2 days |

**For TTRPGs:** marker is essential despite speed - pymupdf4llm loses 40%+ content
**For scientific papers:** Use pymupdf4llm for simple layouts, marker for complex figures/tables

## Validation

### Agentic Validation (Claude Vision)

```bash
export ANTHROPIC_API_KEY="your-key"

# Create ground truth annotations
python src/create_ground_truth.py docs/example.pdf --suggest

# Validate conversion quality
python src/agentic_validator.py ground_truth/images/page_005.png outputs/marker/example.md
```

Compares PDF page images with markdown output, scoring:
- Body text accuracy
- Table preservation
- Citation/reference extraction
- Sidebar/callout detection
- Layout preservation
- Structural elements

**Cost:** ~$0.02-0.03 per page

## Key Findings

### 1. No Universal Tool

- **pymupdf4llm**: 7.5/10 on simple layouts, 0/10 on TTRPG stat blocks
- **marker**: 9.5/10 on TTRPG stat blocks, 9.0/10 on scientific papers (but 179x slower)
- **Document type matters more than tool quality**

### 2. TTRPG Example: Nested Structure

pymupdf4llm output (BROKEN):
```
3 Curse! The demon points... Roll D6:
1 The victim vomits a frog...
```

marker output (PERFECT):
```markdown
- 3 **Curse!** The demon points... Roll D6:
  - 1 **The victim vomits a frog...**
```

### 3. Scientific Papers: Both Work Well

**Published papers:** Both tools produce clean citations and references
**bioRxiv preprints:** Both show Paperpile citation artifacts (draft tool pollution - disappears in published versions)

### 4. Structured Data Extraction Quality

From marker markdown using regex parsers:
- **D&D 5e monsters:** 9.5/10 (192/192 extracted, 100% name/stats/abilities)
- **D&D 5e items:** 7.5/10 (625/625 extracted, 88% type/rarity)

marker's output is clean enough for production-ready automated extraction.

## Sample Data

### TTRPG PDFs (`docs/`)
- **DB_Rules_v2.pdf** (116 pages) - Dragonbane rules, nested D6 tables, sidebars
- **Dragonix_Deadly_Denizens_Volume_I_v1.03.pdf** (368 pages) - 192 monster stat blocks
- **VaultOfMagic-5E.pdf** (73MB) - 625 magic items

### Scientific Papers (`docs/`)
- **2023.09.19.558401v4.full.pdf** - bioRxiv preprint (has Paperpile artifacts)
- **pcbi.1003452.pdf** - PLoS Computational Biology (clean)
- **annurev-biochem-052621-092014.pdf** - Annual Reviews Biochemistry (31 pages)
- **1-s2.0-S0959440X25001708-main.pdf** - Current Opinion in Structural Biology (8 pages)
- **s41592-025-02743-x.pdf**, **s41592-025-02831-y.pdf** - Nature Methods

## Tech Stack

- **Python 3.11+** with conda environment `pdf2md`
- **marker-pdf**: Complex layouts, complete extraction
- **pymupdf4llm**: Simple layouts, fast processing
- **Claude Sonnet 4**: Vision API for validation
- **PostgreSQL**: Deferred to Phase 3 (structured data storage)

## Development Principles

1. **Test on diverse document types** before committing to a tool
2. **Spot check for content loss** - page counts, random sampling
3. **Use agentic validator** to avoid manual review bottlenecks
4. **Domain-specific tools** - no one-size-fits-all solution

## Next Steps

### Completed (Phase 1 & 2)
- ✅ Tool comparison across document types
- ✅ TTRPG conversion (marker essential)
- ✅ Scientific paper conversion (both tools work)
- ✅ Structured data extraction (9.5/10 quality for monsters)
- ✅ Regex parsers for D&D 5e content

### In Progress
- 🔄 Current Opinion paper conversion (marker running)
- 🔄 Complete scientific paper benchmark documentation

### Planned (Phase 3)
- PostgreSQL storage for extracted data
- Batch processing pipeline
- Quality metrics dashboard
- LLM post-processing for edge cases

## More Information

See [CLAUDE.md](CLAUDE.md) for:
- Complete PDF decomposition challenges
- Detailed tool comparison with benchmarks
- Domain-specific findings (TTRPGs vs Scientific Papers)
- Structured data extraction results
- All usage examples and commands
- Development principles and lessons learned
