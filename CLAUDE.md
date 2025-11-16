# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

PDF to Markdown conversion project focused on **decomposing complex PDF layouts into searchable, structured data** suitable for LLM context windows and downstream processing.

**The Core Challenge: PDF Layout Ambiguity**

PDFs are designed for human visual consumption, not machine parsing. They lack semantic structure - a "table" is just text positioned at specific coordinates, not a data structure. Critical challenges include:

1. **Distinguishing structural elements**: Body text vs. tables vs. captions vs. sidebars vs. references
2. **Preserving hierarchy**: Nested lists, indented sub-items, multi-level tables
3. **Handling multi-column layouts**: Reading order disambiguation
4. **Citation/reference integrity**: Superscripts, hyperlinks, numbered references
5. **Figure/table extraction**: Images, captions, and their relationships
6. **Dense formatting**: Stat blocks, equations, chemical formulas, complex notation

No single tool handles all PDF types well. Success requires understanding which layouts each tool can reliably decompose.

**Project Goals:**
- Convert PDFs to searchable, LLM-friendly Markdown
- Preserve structural semantics (what is this element?)
- Enable downstream structured data extraction (JSON, SQL)
- Support batch processing (5-500 PDFs initially)

**Three-Phase Approach:**
1. **Phase 1 (Conversion)**: Test marker-pdf, pymupdf4llm, docling on diverse PDF types
2. **Phase 2 (Extraction)**: Build regex/LLM parsers to extract structured JSON from markdown
3. **Phase 3 (Scale)**: Pipeline with batch processing, quality metrics, PostgreSQL storage

## Test Domains

We test on two deliberately challenging PDF types to stress-test tool capabilities:

### Domain 1: TTRPG (Tabletop Role-Playing Game) PDFs

**Why TTRPGs are hard:**
- **Stat blocks**: Dense, multi-column boxes with game statistics (AC, HP, attacks, etc.)
- **Nested tables**: D6/D12 rollable tables with hierarchical options (e.g., attack options with sub-effects)
- **Side-by-side columns**: Name tables, spell lists split across page width
- **Decorative elements**: Bordered boxes, ornate headers, background textures
- **Mixed content**: Narrative text + crunchy game rules + reference tables

**Test PDFs:**
- DB_Rules_v2.pdf (116 pages, Dragonbane rules) - stat blocks, sidebars, nested D6 tables
- Dragonix_Deadly_Denizens_Volume_I_v1.03.pdf (368 pages) - 192 monster stat blocks
- VaultOfMagic-5E.pdf (73MB) - 625 magic items with dual-structure "fabled" items

**Critical test**: Can the tool extract a complete D6 attack table with sub-options correctly indented? pymupdf4llm fails this (0% structure preservation), marker succeeds (100%).

### Domain 2: Scientific Papers

**Why scientific papers are hard:**
- **Citations**: Numbered references `[1-3]`, superscripts, potential draft artifacts (Paperpile)
- **Equations**: LaTeX, inline formulas, multi-line derivations
- **Figures/Tables**: Multi-panel figures, complex tables, figure captions spanning paragraphs
- **Front matter**: Author affiliations with superscripts, funding statements, abstracts
- **References section**: Italicized journal names, DOI links, structured bibliographies
- **Column layouts**: Two-column journal format with reading order challenges

**Test PDFs:**
- 2023.09.19.558401v4.full.pdf (bioRxiv preprint) - has Paperpile artifacts
- pcbi.1003452.pdf (PLoS Computational Biology) - clean published format
- annurev-biochem-052621-092014.pdf (Annual Reviews Biochemistry, 31 pages) - review article
- 1-s2.0-S0959440X25001708-main.pdf (Current Opinion in Structural Biology, 8 pages)
- s41592-025-02743-x.pdf, s41592-025-02831-y.pdf (Nature Methods)

**Critical test**: Do citations come through as clean `[1-4]` or polluted with `https://paperpile.com/...` links? Do references have proper italics and structure?

## Tool Comparison by Domain

### marker-pdf: Best for Complex Layouts

**Strengths:**
- ✅ **Nested structure preservation**: Perfect indentation for hierarchical tables/lists
- ✅ **Sidebar/callout detection**: Green boxes, warning panels, rule clarifications
- ✅ **Complete content extraction**: Never skips sections (unlike pymupdf4llm)
- ✅ **OCR for embedded images**: Extracts text from stat box images
- ✅ **Multi-column handling**: Better reading order than alternatives

**Weaknesses:**
- ❌ **Speed**: ~15-18 sec/page (vs <0.03 sec/page for pymupdf4llm)
- ❌ **Setup**: 4-5GB model downloads on first run
- ❌ **Side-by-side table splitting**: D6 name tables split into entries 1-3, then 4-6
- ❌ **Processing time for papers**: 2-4 min/page for dense scientific papers

**Recommended for:**
- TTRPG PDFs with stat blocks, nested tables, sidebars
- Documents where **completeness > speed**
- PDFs where pymupdf4llm loses content (test first!)

**TTRPG Benchmark (DB_Rules_v2, 116 pages):**
- Processing Time: 29 min 45 sec (~15.4 sec/page)
- Stat block extraction: 100% (text extracted, borders as images)
- Nested D6 attack tables: Perfect indentation
- Sidebars: 100% captured
- D12 MISHAP table: 12/12 entries (vs 1/12 for pymupdf4llm)

**Scientific Paper Benchmark:**
- Annual Reviews (31 pages): ~80 minutes (~2.6 min/page)
- Current Opinion (8 pages): ~3-5 minutes (in progress)
- Citations: Clean `[1, 2]` format, italicized journal names
- References: Simple numbered lists, zero hyperlink pollution

### pymupdf4llm: Best for Simple Layouts

**Strengths:**
- ✅ **Speed**: <0.03 sec/page (~179x faster than marker)
- ✅ **Zero setup**: No model downloads, works immediately
- ✅ **Published scientific papers**: Excellent for single-column text with simple citations
- ✅ **Batch processing**: 100 PDFs in <15 minutes vs 6 days for marker

**Weaknesses:**
- ❌ **TTRPG PDFs**: Catastrophic data loss
  - Entire sections missing (ORC stat block completely absent)
  - Nested tables destroyed (zero indentation)
  - Sidebars completely lost
  - D12 MISHAP table: 1/12 entries extracted
  - Side-by-side tables read column-by-column (broken)
- ❌ **No list formatting**: Bare numbers instead of markdown lists
- ❌ **Skips content**: Unpredictable what gets missed

**Recommended for:**
- Published scientific papers (PLoS, Annual Reviews, Nature)
- Single-column documents with simple structure
- Batch processing where speed matters
- Documents where you can verify no content loss (compare page counts, spot check)

**DO NOT use for:**
- TTRPGs (unless you verify manually - likely to lose critical content)
- Documents with complex nested structures
- Anything with sidebars/callouts
- Multi-column layouts with side-by-side content

**Scientific Paper Benchmark (PLoS Computational Biology):**
- Citations: Clean `[1–4]`, `[2,6]`, `[7–9]`
- References: Simple numbered lists
- Quality: Excellent for this document type
- Speed: <10 seconds for full PDF

**TTRPG Failure Mode (DB_Rules_v2):**
```
pymupdf4llm output:
3 Curse! The demon points... Roll D6:
1 The victim vomits a frog...
2 Any gold or silver...

marker output:
- 3 **Curse!** The demon points... Roll D6:
  - 1 **The victim vomits a frog...**
  - 2 **Any gold or silver...**
```
The 179x speed advantage is **irrelevant** when critical game content is lost.

### docling: Deprecated

**Do not use** - lowest quality (6.6/10), slowest (39 min for 368 pages), severe OCR issues even with proper English configuration, high resource usage (10GB RAM, 380% CPU).

## Domain-Specific Findings

### TTRPG PDFs: marker-pdf is Essential

**Tested on DB_Rules_v2 (116 pages):**

| Tool | Stat Blocks | Nested Tables | Sidebars | Speed |
|------|-------------|---------------|----------|-------|
| **marker** | ✅ 100% | ✅ Perfect indentation | ✅ 100% | 29 min |
| pymupdf4llm | ❌ Missing sections | ❌ 0% structure | ❌ 0% | <10 sec |

**Why marker is essential:**
1. **Nested structure**: D6 curse effects properly indented under main attack #3
2. **No content loss**: Extracts sections pymupdf4llm completely skips
3. **Sidebar detection**: Green callout boxes with optional rules captured
4. **Table handling**: D12 MISHAP table gets 12/12 entries vs 1/12

**Known Limitations (minor):**
- **Side-by-side tables**: Split into two separate tables (e.g., D6 FIRST NAME entries 1-3, then 4-6)
  - **Root cause**: Marker correctly detects side-by-side columns as separate tables in PDF layout
  - **Impact**: Low - all data preserved, just reorganized differently
  - **Tested fix**: Increased table merge thresholds - **FAILED** - these are physically separate tables
  - **Workaround**: Accept as-is or use `src/fix_split_tables.py` (in development)
- **Stat box decorative borders**: Saved as separate images (stat text is extracted to markdown)

### Scientific Papers: Both Tools Work Well (for different reasons)

**Tested on 6 papers (bioRxiv, PLoS, Annual Reviews, Nature Methods, Current Opinion):**

| Journal Type | Citations | References | Recommended Tool | Why |
|--------------|-----------|------------|------------------|-----|
| **PLoS** | Clean `[1–4]` | Simple lists | pymupdf4llm | Fast, perfect quality |
| **Annual Reviews** | Clean `[1, 2]` | Italicized journals | marker | Dense layout, 31 pages |
| **bioRxiv (preprints)** | `[1–3](paperpile.com/...)` | Hyperlink pollution | Either | Draft artifact, not tool's fault |
| **Nature Methods** | TBD | TBD | marker | Complex multi-panel figures |

**Key Findings:**

1. **Published papers are clean**: PLoS and Annual Reviews both produced excellent markdown with proper citation format
2. **bioRxiv preprints have Paperpile artifacts**: Citation management tool leaves `https://paperpile.com/c/...` links - disappear in published versions
3. **marker is slower but thorough**: 2-4 min/page vs <1 sec, but captures complex figures/tables
4. **pymupdf4llm excels at simple layouts**: Single-column text with numbered citations works perfectly

**Example: Annual Reviews References (marker output)**
```markdown
#### **LITERATURE CITED**

- 1. Zaremba-Niedzwiedzka K, Caceres EF, Saw JH, Backstrom D, Juzokaite L, et al. 2017. Asgard archaea illuminate the origin of eukaryotic cellular complexity. *Nature* 541:353–58
- 2. Martijn J, Vosseberg J, Guy L, Offre P, Ettema TJG. 2018. Deep mitochondrial origin outside the sampled alphaproteobacteria. *Nature* 557:101–5
```
Perfect italics, clean structure, zero hyperlink pollution.

## Structured Data Extraction (Phase 2)

After converting PDFs to markdown, we built regex-based parsers to extract structured JSON. Results show marker's output is clean enough for high-quality automated extraction.

### TTRPG: 5e Monster Stat Blocks (src/parse_5e_statblock.py)

**Source:** Dragonix Deadly Denizens (368 pages) → 192 stat blocks extracted

**Quality Metrics:**
- ✅ **Name, Size/Type, AC, HP:** 100% (192/192)
- ✅ **Ability Scores:** 100% (192/192) - handles 3 different markdown formats
- ✅ **Actions:** 98% (188/192)
- ✅ **Saving Throws/Skills:** 100% (192/192)
- ✅ **Legendary Actions:** 44% (85/192) - *correct*, only legendary monsters have these

**Overall Score: 9.5/10** - Production ready for SQL import

**Key Insight:** marker produces 3 different ability score formats depending on PDF layout:
1. Markdown table: `| STR | DEX | CON |`
2. Inline bold: `**STR DEX CON INT WIS CHA** 18 (+4) 14 (+2)...`
3. Separated STR: `*STR* **DEX CON INT WIS CHA** 10 (+0)...`

Parser handles all three formats sequentially, achieving 100% extraction.

### TTRPG: 5e Magic Items (src/parse_5e_items.py)

**Source:** Vault of Magic (11,856 lines) → 625 items extracted

**Quality Metrics:**
- ✅ **Name:** 100% (625/625)
- ✅ **Type/Category/Rarity:** 88.2% (551/625)
- ✅ **Attunement:** 45.9% (287/625) - *correct*, most items don't require it
- ✅ **Description:** 99.7% (623/625)

**Overall Score: 7.5/10** - Good baseline, LLM post-processing recommended for edge cases

**Challenges:**
1. **Fabled items** have dual structure: lore section (`# CAPS`) + mechanics (`#### Title Case`)
2. **Type lines** can appear 10-30 lines after header (vs immediately for stat blocks)
3. **74 unknown items** (11.8%) - likely TOC/chapter headers getting picked up
4. **Description boundaries** - some bleed into appendix or next item

**Rarity Distribution:**
- Rare: 30.2%, Uncommon: 26.7%, Common: 12.5%, Very Rare: 10.7%
- **Fabled: 3.5%** (22 scaling items with level-based progression)
- Legendary: 4.5%, Unknown: 11.8%

## Commands

### Setup
```bash
# Activate conda environment
conda activate pdf2md

# Environment should already have all dependencies installed
# If not, install them:
pip install -r requirements.txt
```

### Running Conversions

**Recommended: Single PDF with marker (complex layouts):**
```bash
marker_single docs/example.pdf --output_dir outputs/marker

# Or specific pages only
marker_single docs/example.pdf --output_dir outputs/marker --page_range "5,23,47"
```

**Fast: pymupdf4llm (simple layouts, verify no content loss):**
```bash
python src/convert_pymupdf4llm.py docs/example.pdf outputs/pymupdf4llm
```

**Batch: All approaches on all PDFs (for benchmarking):**
```bash
python src/run_all_conversions.py
```

### Optional Post-Processing

**OCR stat box images (rarely needed):**
```bash
# Marker already extracts most stat boxes as text
# This script OCRs the rare cases where stat boxes are saved as images
python src/ocr_stat_boxes.py outputs/marker/example/example.md
```

### Creating Ground Truth Annotations

```bash
# Auto-select representative pages
python src/create_ground_truth.py docs/example.pdf --suggest

# Or specify pages manually
python src/create_ground_truth.py docs/example.pdf 5,23,47
```

This creates:
- Annotation JSON template in `ground_truth/`
- Page images in `ground_truth/images/`

### Running Validation

**Validate single page:**
```bash
python src/agentic_validator.py ground_truth/images/example_page_005.png outputs/marker/example.md
```

**Batch validate all approaches:**
```bash
export ANTHROPIC_API_KEY="your-key-here"
python src/batch_validate.py
```

This generates:
- Individual validation results: `benchmarks/*_validation.json`
- Comparison reports: `benchmarks/*_comparison.md`

### Benchmarking (Non-Agentic)

```bash
# Structural validation only (no API calls)
python src/benchmark.py outputs/marker/example.md
```

### Structured Data Extraction

```bash
# Parse 5e stat blocks from marker markdown
python src/parse_5e_statblock.py outputs/marker/Dragonix/Dragonix.md
# Creates data/monsters/*.json (192 files, 711 KB)

# Parse magic items from marker markdown
python src/parse_5e_items.py outputs/marker/VaultOfMagic-5E/VaultOfMagic-5E.md
# Creates data/items/*.json (625 files, 987 KB)
```

## Quality Validation

The project uses a two-tier validation approach:

**1. Automated Structural Validation (no tokens):**
- Markdown syntax validation
- Element counting (tables, lists, references)
- Layout metrics (text density, page coverage)
- Run via `src/benchmark.py`

**2. Agentic Validation (Claude vision API):**
- Compares PDF page images with markdown output
- Scores element detection accuracy (0-10 per category):
  - Body text accuracy
  - Table preservation
  - Caption detection
  - Sidebar/callout detection
  - Reference extraction
  - Layout preservation
  - Structural elements
- Provides diagnostic feedback and improvement suggestions
- Run via `src/batch_validate.py`
- Cost: ~$0.02-0.03 per page

## Tech Stack

- **Language**: Python
- **Conda Environment**: pdf2md
- **PDF Processing**: marker-pdf (primary), pymupdf4llm (fallback for simple layouts)
- **Validation**: Claude API (vision) for quality scoring
- **Database**: PostgreSQL (deferred to Phase 3)

## Sample Data

### TTRPG PDFs (`docs/`)
- **Beastheart and Monstrous Companions - Color.pdf** (368 pages, 43MB) - primary benchmark
- **DB_Rules_v2.pdf** (116 pages, 19MB) - Dragonbane rules, used for comprehensive benchmarking
- **Dragonix_Deadly_Denizens_Volume_I_v1.03.pdf** (137MB) - 192 monster stat blocks
- **VaultOfMagic-5E.pdf** (73MB) - 625 magic items

### Scientific Papers (`docs/`, in `outputs/test_papers/`)
- **2023.09.19.558401v4.full.pdf** - bioRxiv preprint (has Paperpile artifacts)
- **pcbi.1003452.pdf** - PLoS Computational Biology (clean published format)
- **annurev-biochem-052621-092014.pdf** - Annual Reviews Biochemistry (31 pages)
- **1-s2.0-S0959440X25001708-main.pdf** - Current Opinion in Structural Biology (8 pages)
- **s41592-025-02743-x.pdf**, **s41592-025-02831-y.pdf** - Nature Methods

## Key Files

### Conversion Tools
- **src/convert_marker.py**: marker-pdf wrapper
- **src/convert_pymupdf4llm.py**: pymupdf4llm wrapper
- **src/convert_docling.py**: docling wrapper (deprecated)
- **src/run_all_conversions.py**: Batch runner for all approaches

### Structured Data Extraction (Phase 2)
- **src/parse_5e_statblock.py**: Parse 5e monster stat blocks from marker markdown → JSON (9.5/10 quality)
- **src/parse_5e_items.py**: Parse 5e magic items from marker markdown → JSON (7.5/10 quality)
- **schemas/5e_statblock_schema.json**: JSON Schema for 5e monsters
- **schemas/5e_statblock_schema.sql**: PostgreSQL schema for 5e monsters (hybrid JSONB approach)
- **PARSING_RESULTS.md**: Complete parsing quality analysis

### Validation Tools
- **src/create_ground_truth.py**: Generate annotation templates
- **src/agentic_validator.py**: Claude vision-based validator
- **src/batch_validate.py**: Batch validation runner
- **src/benchmark.py**: Structural validation (non-agentic)
- **evaluation_criteria.md**: Complete scoring methodology

### Utilities
- **src/ocr_stat_boxes.py**: OCR stat box images (rarely needed)
- **src/fix_split_tables.py**: Fix side-by-side D6 tables split by marker (in development)
- **src/cleanup_unicode.py**: Clean up Unicode encoding issues

## Development Principles

1. **Test on diverse document types** before committing to a tool
2. **Spot check for content loss** - page counts, random sampling, known problematic sections
3. **Use agentic validator** to avoid manual review bottlenecks
4. **Build incrementally** - benchmark before optimizing
5. **Domain-specific tools** - no one-size-fits-all solution for PDFs

## Performance at Scale

| PDF Count | Pages | pymupdf4llm | marker | docling |
|-----------|-------|-------------|--------|---------|
| 1 PDF | 368 | <10 sec | ~90 min | 39 min |
| 10 PDFs | 3,680 | <2 min | ~15 hours | ~6.5 hours |
| 100 PDFs | 36,800 | <15 min | ~6 days | ~2.7 days |

**Conclusion:** pymupdf4llm enables batch processing hundreds of PDFs in minutes vs days - **but only if it doesn't lose content**. Always test first on representative samples.

## Critical Lessons Learned

### 1. Validation Methodology Error

Initial validation incorrectly scored pymupdf4llm as 1.0/10 because:
- pymupdf4llm outputs full-document markdown (4112 lines for 368 pages)
- We passed entire file to validator
- Validator compared page 5 image to beginning of file (credits page)

**Corrected approach:**
```bash
# Extract relevant page section before validation
sed -n '366,550p' full_markdown.md > page5_section.md
python src/agentic_validator.py page5.png page5_section.md
```

**Key insight:** When tools output full-document markdown, must extract page sections for validation.

### 2. Document Type Matters More Than Tool Quality

- pymupdf4llm: 7.5/10 on simple layouts, 0/10 on TTRPG stat blocks
- marker: 9.5/10 on TTRPG stat blocks, 9.0/10 on scientific papers (but 179x slower)
- **No universal winner** - tool choice depends entirely on PDF structure

### 3. bioRxiv Preprints vs Published Papers

bioRxiv papers may have citation management artifacts:
- Citations: `[1–3](https://paperpile.com/c/pK4Ch9/...)`
- References: Hyperlink pollution from draft tools
- **Not the converter's fault** - artifact disappears in published versions
- PLoS/Annual Reviews/Nature have clean citations

### 4. marker Parameter Tuning Has Limits

**Test: Side-by-side D6 table merging**
- Increased `--horizontal_table_distance_threshold 75`, `--vertical_table_distance_threshold 50`
- **Result**: No improvement
- **Root cause**: These are physically separate tables in the PDF layout - marker is correct
- **Conclusion**: Parameter tuning can't solve semantic understanding problems

### 5. Speed vs Completeness Trade-off is Real

For TTRPGs:
- pymupdf4llm: 179x faster, but loses entire sections (ORC stat block completely missing)
- marker: 29 minutes for 116 pages, but 100% content extraction
- **Speed is irrelevant if content is lost**

For scientific papers:
- Both tools work well on published papers
- pymupdf4llm is faster, marker handles complex figures/tables better
- **Use pymupdf4llm unless you need marker's advanced layout handling**

## LLM Integration Analysis

marker-pdf has an experimental `--use_llm` flag for semantic understanding. We couldn't test it (blocked by API key naming - expects `claude_api_key` not `ANTHROPIC_API_KEY`), but here's what it might improve:

### Potential Improvements

1. **Side-by-side table merging**: D6 name tables currently split into entries 1-3, then 4-6
2. **Broken table reconstruction**: 1156 instances in VaultOfMagic rendered as single long lines
3. **Fabled item boundary detection**: Dual-header items confuse parser (74 unknown items)
4. **Type line extraction from lore**: Type/rarity buried in narrative text (11.8% items missing)

### Trade-Off Analysis

| Aspect | No LLM (Current) | With LLM (Estimate) |
|--------|------------------|---------------------|
| **Speed** | ~18 sec/page | ~30-60 sec/page |
| **Cost** | $0 | ~$0.10-0.30 per PDF |
| **Quality: Stat blocks** | 9.5/10 | 9.5-9.8/10 (marginal) |
| **Quality: Magic items** | 7.5/10 | 8.5-9.0/10 (significant) |
| **Quality: Tables** | 6.0/10 (1156 broken) | 9.0/10 |

### Recommended Approach: Hybrid

1. **Use marker without LLM** for initial conversion (~18 sec/page, free)
2. **Regex parsing** for well-structured content (stat blocks: 9.5/10)
3. **Claude post-processing** for specific problem areas:
   - Merge split D6 tables (known locations)
   - Fix broken item lookup tables (1156 instances)
   - Extract type lines from unknown items (74 items)
   - Clean description boundaries

**Why this is better:**
- **Targeted**: Only use LLM on actual problem areas, not every page
- **Cost-effective**: ~74 items × $0.01 = $0.74 vs entire PDF × $0.10-0.30
- **Faster**: Bulk conversion remains fast
- **More control**: Can iterate on prompts for specific issues
- **Better results**: Can use stronger models (Opus) for hard cases

Given our hybrid approach works well (9.5/10 for stat blocks, 7.5/10 for items with clear path to 9.0/10), pursuing marker LLM mode is **low priority**.
