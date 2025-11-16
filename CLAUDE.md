# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

General-purpose PDF to Markdown conversion project focused on preserving and distinguishing document structure. The goal is to convert PDFs into searchable, compact Markdown format suitable for use in LLM context windows.

**Core objective:** Accurately distinguish and preserve different document elements:
- Body text (e.g., grant text, narrative content)
- Tables
- Table captions
- References/citations
- Sidebars
- Other structured elements

**Initial test domain:** TTRPG (Tabletop Role-Playing Game) PDFs are used as initial test cases because they contain complex document layouts (stat blocks, multi-column layouts, sidebars, tables) that stress-test conversion quality.

**Key characteristics:**
- Target scale: 5-500 PDFs initially (test/toy project, scale if successful)
- Output must be searchable and LLM-friendly
- Consistency within individual PDFs is sufficient initially

## Architecture

The project follows a phased approach:

1. **Phase 1 (Baseline)**: Use conversion tools (pymupdf4llm primary, marker-pdf fallback)
2. **Phase 2 (Cleanup)**: Optional LLM-assisted post-processing for complex stat blocks and tables
3. **Phase 3 (Scale)**: Pipeline with batch processing, quality metrics, and PostgreSQL tracking

### Primary Tool: marker-pdf

After comprehensive head-to-head benchmarking on TTRPG PDFs, **marker-pdf is the ONLY viable tool** for this use case:

**Benchmark Results (116-page TTRPG PDF - DB_Rules_v2):**
- **Processing Time**: 29 min 45 sec (~15.4 sec/page)
- **Stat Box Extraction**: Text extracted automatically + decorative borders as images
- **Nested Tables**: Perfect indentation and structure preservation
- **Sidebars**: Fully captured as section headers
- **Setup**: 4-5GB model downloads on first run (cached permanently)

**Critical Capabilities for TTRPGs:**
- ✅ **Nested D6 attack tables** - Perfect indentation (sub-items under parent entries)
- ✅ **Sidebar preservation** - Rules clarifications fully captured
- ✅ **Complete stat block extraction** - No data loss
- ✅ **Stat box text extraction** - Ferocity, Movement, Armor, HP automatically OCR'd
- ✅ **Rollable table structure** - D12 MISHAP, D6 ATTACK all entries preserved
- ✅ **Proper markdown lists** - Hierarchical structure maintained
- ✅ **Image extraction** - 14MB of illustrations preserved separately

**Why marker is essential:**
1. **Nested structure**: D6 curse effects properly indented under main attack #3
2. **No content loss**: Extracts sections pymupdf4llm completely skips (e.g., entire ORC stat block)
3. **Sidebar detection**: Green callout boxes with optional rules captured
4. **Table handling**: D12 MISHAP table (12 entries) vs pymupdf4llm (1 entry)

### ❌ Unsuitable Tool: pymupdf4llm

**DO NOT USE pymupdf4llm for TTRPG PDFs** - causes catastrophic data loss:

**Critical Failures on DB_Rules_v2 (116-page TTRPG PDF):**
- ❌ **Entire sections missing** - ORC stat block completely absent (no header, no stats)
- ❌ **Nested tables destroyed** - D6 attack sub-tables have zero indentation
- ❌ **Sidebars completely lost** - All green callout boxes vanish
- ❌ **Table entries missing** - D12 MISHAP: 1/12 entries extracted (pymupdf4llm) vs 12/12 (marker)
- ❌ **No list formatting** - Bare numbers instead of markdown lists
- ❌ **Side-by-side tables broken** - Read column-by-column instead of row-by-row

**Example: Demon Stat Block**

pymupdf4llm output:
```
3 Curse! The demon points... Roll D6:
1 The victim vomits a frog...
2 Any gold or silver...
```
(No indentation, impossible to tell curse effects are nested under attack #3)

marker output:
```markdown
- 3 **Curse!** The demon points... Roll D6:
  - 1 **The victim vomits a frog...**
  - 2 **Any gold or silver...**
```
(Perfect nested structure, programmatically parseable)

**Conclusion**: The 179x speed advantage of pymupdf4llm is **irrelevant** when it loses critical game content. For TTRPG use cases (stat blocks, sidebars, nested tables), pymupdf4llm is fundamentally unsuitable.

**Known Limitations of marker (minor):**
- **Side-by-side tables**: Split into two separate tables (e.g., D6 FIRST NAME entries 1-3, then 4-6)
  - **Root cause**: Marker correctly detects side-by-side columns as separate tables in PDF layout
  - **Tested fix**: Increased table merge thresholds (`--horizontal_table_distance_threshold 75`, `--vertical_table_distance_threshold 50`) - **FAILED** - no improvement
  - **Reason for failure**: These are physically separate tables in the PDF, not tables that need merging
  - **Workaround**: Manually merge or use `src/fix_split_tables.py` (in development, detection logic needs debugging)
  - **Impact**: Low - all data preserved, just reorganized differently. Affects name tables and similar reference content, core stats are perfectly preserved
- **Stat box decorative borders**: Saved as separate images
  - Not an issue - stat text is already extracted to markdown

### Deprecated: docling

**Do not use docling** for this use case:
- Lowest quality score (6.6/10)
- Slowest processing (39 min vs <10 sec for 368 pages)
- Severe OCR issues even with proper English configuration
- Worst layout handling (4/10)
- High resource usage (10GB RAM, 380% CPU)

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

**Recommended: Single PDF with marker (TTRPG PDFs):**
```bash
marker_single docs/example.pdf --output_dir outputs/marker

# Or specific pages only
marker_single docs/example.pdf --output_dir outputs/marker --page_range "5,23,47"
```

**Optional: OCR stat box images (rarely needed):**
```bash
# Marker already extracts most stat boxes as text
# This script OCRs the rare cases where stat boxes are saved as images
python src/ocr_stat_boxes.py outputs/marker/example/example.md
```

**Not recommended: pymupdf4llm (causes data loss on TTRPG PDFs):**
```bash
python src/convert_pymupdf4llm.py docs/example.pdf outputs/pymupdf4llm
```

**All approaches on all PDFs (for benchmarking):**
```bash
python src/run_all_conversions.py
```

This will run marker-pdf, pymupdf4llm, and docling on all PDFs in `docs/`.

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

## Tech Stack

- **Language**: Python
- **Conda Environment**: pdf2md
- **PDF Processing**: marker-pdf, pymupdf4llm, docling
- **Validation**: Claude API (vision) for quality scoring
- **Database**: PostgreSQL (deferred to Phase 3)

## Sample Data

Test PDFs are located in `docs/`:
- Beastheart and Monstrous Companions - Color.pdf (368 pages, 43MB) - primary benchmark test
- DB_Rules_v2.pdf (116 pages, 19MB) - Dragonbane rules
- VaultOfMagic-5E.pdf
- Dragonix_Deadly_Denizens_Volume_I_v1.03.pdf

All are TTRPG documents chosen for complex layouts (multi-column, stat blocks, sidebars, tables).

## Benchmarking Workflow

1. **Create ground truth annotations:**
   ```bash
   python src/create_ground_truth.py docs/example.pdf --suggest
   ```

2. **Run all conversion approaches:**
   ```bash
   python src/run_all_conversions.py
   ```

3. **Validate with agentic validator:**
   ```bash
   export ANTHROPIC_API_KEY="your-key"
   python src/batch_validate.py
   ```

4. **Review comparison reports:**
   Check `benchmarks/*_comparison.md` for detailed analysis and recommendations

5. **Iterate:**
   Based on validator suggestions, adjust conversion parameters and re-run

## Key Files

### Conversion Tools
- **src/convert_marker.py**: marker-pdf wrapper (primary tool for TTRPGs)
- **src/convert_pymupdf4llm.py**: pymupdf4llm wrapper (not recommended for TTRPGs)
- **src/convert_docling.py**: docling wrapper (deprecated)
- **src/run_all_conversions.py**: Batch runner for all approaches

### Structured Data Extraction (Phase 2)
- **src/parse_5e_statblock.py**: Parse 5e monster stat blocks from marker markdown → JSON (9.5/10 quality, 100% ability scores)
- **src/parse_5e_items.py**: Parse 5e magic items from marker markdown → JSON (7.5/10 quality, 88% type/rarity extraction)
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
- **src/ocr_stat_boxes.py**: OCR stat box images (rarely needed - marker extracts most as text)
- **src/fix_split_tables.py**: Fix side-by-side D6 tables split by marker (in development)
- **src/cleanup_unicode.py**: Clean up Unicode encoding issues

## Development Principles

1. Always ask clarifying questions before implementation
2. Test on representative samples before scaling
3. Use agentic validator to avoid manual review bottlenecks
4. Build incrementally - benchmark before optimizing

## Benchmark Findings

### Tool Comparison (Beastheart 368-page PDF, Page 5 validation)

| Tool | Overall Score | Body Text | Tables | Sidebars | Layout | Structure | Speed (full PDF) |
|------|---------------|-----------|--------|----------|--------|-----------|------------------|
| **pymupdf4llm** | **7.5/10** | **8/10** | N/A | 6/10 | **7/10** | **9/10** | **<10 sec** |
| marker-pdf | 6.8/10 | 6/10 | **8/10** | **7/10** | 5/10 | 8/10 | ~90 min (est) |
| docling | 6.6/10 | 6/10 | **8/10** | **7/10** | 4/10 | 8/10 | 39 min |

**Winner:** pymupdf4llm (highest quality, 500x faster than marker, zero setup)

### Critical Lessons Learned

**1. Validation Methodology Error**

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

**Result:** True score was 7.5/10 (highest of all tools)

**Key insight:** When tools output full-document markdown, must extract page sections for validation.

**2. docling OCR Configuration Issue**

docling defaulted to Chinese OCR models (ch_PP-OCRv4) causing severe corruption:
- "Bag of Rats" → "Bfiffi ff Rfifl-"
- "Companion Barding" → "Cfiffiff fl-fifl B GLYPH<25>GLYPH<24>"

**Fix:**
```python
from docling.datamodel.pipeline_options import EasyOcrOptions
pipeline_options.ocr_options = EasyOcrOptions(lang=["en"])
```

**Result:** Improved but still slower and lower quality than pymupdf4llm.

**3. marker Performance**

marker requires 4-5GB model downloads on first run (cached permanently):
- Layout detection model
- Text recognition model
- Detection model
- OCR model

Processing time: ~15 sec/page (vs <0.03 sec/page for pymupdf4llm)

### Performance at Scale

| PDF Count | Pages | pymupdf4llm | marker | docling |
|-----------|-------|-------------|--------|---------|
| 1 PDF | 368 | <10 sec | ~90 min | 39 min |
| 10 PDFs | 3,680 | <2 min | ~15 hours | ~6.5 hours |
| 100 PDFs | 36,800 | <15 min | ~6 days | ~2.7 days |

**Conclusion:** pymupdf4llm enables batch processing hundreds of PDFs in minutes vs days.

### Validation Costs (Claude API)

- ~$0.02-0.03 per page validation
- Total spent on benchmarking: ~$0.09 (3 tools × 1 page)
- Images compressed to <5MB using progressive JPEG (quality 95→50, resize if needed)
- Model used: claude-sonnet-4-20250514

### Recommended Configuration

**pymupdf4llm (default parameters):**
```python
import pymupdf4llm
md_text = pymupdf4llm.to_markdown(pdf_path)
```

**marker (for complex tables/sidebars):**
```bash
marker_single input.pdf --output_dir outputs/marker --batch_multiplier 2
```

**docling (not recommended, but if needed):**
```python
from docling.datamodel.pipeline_options import PdfPipelineOptions, EasyOcrOptions
from docling.document_converter import PdfFormatOption, DocumentConverter

pipeline_options = PdfPipelineOptions()
pipeline_options.ocr_options = EasyOcrOptions(lang=["en"])

converter = DocumentConverter(
    format_options={"pdf": PdfFormatOption(pipeline_options=pipeline_options)}
)
result = converter.convert(pdf_path)
md_text = result.document.export_to_markdown()
```

See `benchmarks/final_3way_comparison.md` for complete benchmark analysis.

### Marker Parameter Tuning Tests

**Objective:** Improve marker's handling of side-by-side D6 name tables that get split into two separate tables (entries 1-3, then 4-6).

**Test 1: LLM-Assisted Table Processing** (BLOCKED)

Attempted to enable `--use_llm` flag for semantic table understanding:

```bash
marker_single --use_llm --llm_service marker.services.claude.ClaudeService
```

**Result:** Configuration blocked by API key naming requirements
- marker expects `claude_api_key` environment variable (not `ANTHROPIC_API_KEY`)
- Similar issues with Gemini service (`gemini_api_key`)
- No built-in Anthropic service that uses standard `ANTHROPIC_API_KEY`

**Status:** Deferred - marker's default output already 95% perfect, LLM assistance not critical

**Test 2: Table Merge Distance Thresholds** (FAILED)

Hypothesis: Side-by-side tables aren't merging because detection thresholds are too tight.

**Parameters tested:**
```bash
marker_single docs/DB_Rules_v2.pdf \
  --output_dir outputs/marker_wider_tables \
  --page_range "10-11" \
  --horizontal_table_distance_threshold 75 \  # Default: 10
  --vertical_table_distance_threshold 50      # Default: 20
```

**Test case:** Pages 10-11 containing D6 FIRST NAME tables split as:
```markdown
### **D6 FIRST NAME**
- 1 Joruna
- 2 Tym
- 3 Halvelda

### **D6 FIRST NAME**
- 4 Garmander
- 5 Verolun
- 6 Lothar
```

**Result:** No improvement - output identical to default thresholds

**Root cause:** These parameters control merging tables that marker identifies as separate table objects. In this case, the PDF layout has two physically separate side-by-side tables (columns). Marker correctly detects them as separate - the issue is semantic (we want them merged for human readability), not structural (marker's detection is accurate).

**Conclusion:** Parameter tuning cannot solve side-by-side table splitting because it's a semantic understanding problem, not a detection threshold problem. The tables ARE separate in the PDF layout - marker is working correctly.

**Solutions moving forward:**
1. **Accept as-is**: All data preserved and searchable, just reorganized
2. **Post-processing script**: Fix `src/fix_split_tables.py` detection logic
3. **LLM post-processing**: Pass specific sections to Claude for semantic reformatting (e.g., "merge these D6 name tables")
4. **Manual merge**: For small batches (5-10 PDFs), manually fix ~10-20 tables per PDF

## Structured Data Extraction (Phase 2)

After converting PDFs to markdown with marker-pdf, we built regex-based parsers to extract structured JSON data. Results show marker's output is clean enough for high-quality automated extraction.

### Stat Block Parsing (src/parse_5e_statblock.py)

**Source:** Dragonix Deadly Denizens (368 pages) → 192 stat blocks extracted

**Quality Metrics:**
- ✅ **Name, Size/Type, AC, HP:** 100% (192/192)
- ✅ **Ability Scores:** 100% (192/192) - after handling 3 markdown formats
- ✅ **Actions:** 98% (188/192)
- ✅ **Saving Throws/Skills:** 100% (192/192)
- ✅ **Legendary Actions:** 44% (85/192) - *correct*, only legendary monsters have these

**Overall Score: 9.5/10** - Production ready for SQL import

**Key Insight:** marker produces 3 different ability score formats depending on PDF layout:
1. Markdown table: `| STR | DEX | CON |`
2. Inline bold: `**STR DEX CON INT WIS CHA** 18 (+4) 14 (+2)...`
3. Separated STR: `*STR* **DEX CON INT WIS CHA** 10 (+0)...`

Parser handles all three formats sequentially, achieving 100% extraction.

### Magic Item Parsing (src/parse_5e_items.py)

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
3. **74 unknown items** (11.8%) - likely TOC/chapter headers getting picked up as items
4. **Description boundaries** - some bleed into appendix or next item

**Rarity Distribution:**
- Rare: 30.2%, Uncommon: 26.7%, Common: 12.5%, Very Rare: 10.7%
- **Fabled: 3.5%** (22 scaling items with level-based progression)
- Legendary: 4.5%, Unknown: 11.8%

### Parsing Workflow

```bash
# Parse stat blocks from Dragonix markdown
python src/parse_5e_statblock.py outputs/marker/Dragonix/Dragonix.md
# Creates data/monsters/*.json (192 files, 711 KB)

# Parse magic items from Vault of Magic markdown
python src/parse_5e_items.py outputs/marker/VaultOfMagic-5E/VaultOfMagic-5E.md
# Creates data/items/*.json (625 files, 987 KB)
```

### Next Steps for Parsing

1. **Stat blocks:** Ready for PostgreSQL import using `schemas/5e_statblock_schema.sql`
2. **Magic items:** Add TOC/header filters to reduce unknown items from 74 to ~20-30
3. **Optional LLM cleanup:** Use Claude to extract type lines from lore-heavy items
4. **Schema alignment:** Consider aligning magic item output with similar schema structure

See `PARSING_RESULTS.md` for complete analysis.

## LLM Integration Analysis

### What marker's `--use_llm` Flag Could Improve

marker-pdf has an experimental `--use_llm` flag for semantic understanding of document structure. We couldn't test it (blocked by API key naming), but here's what it might change:

#### 1. Side-by-Side Table Merging (Current Issue)
**Problem:** D6 name tables split into two separate tables:
```markdown
### D6 FIRST NAME
- 1 Joruna
- 2 Tym
- 3 Halvelda

### D6 FIRST NAME
- 4 Garmander
- 5 Verolun
- 6 Lothar
```

**What LLM could do:** Recognize these are semantically the same table and merge them
**Current workaround:** Accept as-is (all data preserved) or post-process with Claude
**Impact if fixed:** Medium - affects ~10-20 tables per PDF, all data is preserved just reorganized

#### 2. Broken Table Reconstruction (1156 instances in VaultOfMagic)
**Problem:** Some item lookup tables rendered as single long lines:
```markdown
# MAGIC ITEMS TABLE 21 d100 Magic Item 01–10 Oil of sharpness 11–12 Feather token...
```

**What LLM could do:** Reconstruct table structure from inline text
**Current workaround:** Tables are unreadable, require manual fixing or regex post-processing
**Impact if fixed:** High - 1156 broken tables would become properly formatted

#### 3. Fabled Item Boundary Detection
**Problem:** Items with dual headers confuse parser (74 unknown items = 11.8%):
```markdown
# WANDERER'S BOOK
*Lore section with backstory...*

#### Wanderer's Book
*Wondrous item, fabled (requires attunement)*
```

**What LLM could do:** Understand these are parts of same item, not separate entries
**Current workaround:** Parser stops at `####` boundary, missing mechanics section
**Impact if fixed:** Low-Medium - reduces unknown items from 74 to ~20-30

#### 4. Type Line Extraction from Lore
**Problem:** Type lines buried in narrative text (11.8% items missing type/rarity):
```markdown
# Magic Ring
The ancient wizard crafted this *ring, rare (requires attunement)*
to protect against fire...
```

**What LLM could do:** Extract structured metadata from unstructured narrative
**Current workaround:** Regex searches first 30 lines, misses deeply embedded type lines
**Impact if fixed:** Medium - improves type/rarity extraction from 88% to ~95%

#### 5. Item Description Boundaries
**Problem:** Some items bleed into appendix or next item:
```markdown
17th level. ...transforms into arctic dire wolf...

This appendix contains tables for randomly distributing magic items...
```

**What LLM could do:** Detect semantic end of item even without clear markdown boundary
**Current workaround:** Descriptions include unrelated text
**Impact if fixed:** Low - affects <5% of items, descriptions still usable

### Trade-Off Analysis

| Aspect | No LLM (Current) | With LLM |
|--------|------------------|----------|
| **Speed** | ~18 sec/page | ~30-60 sec/page (estimate) |
| **Cost** | $0 | ~$0.10-0.30 per PDF (vision API calls) |
| **Quality: Stat blocks** | 9.5/10 | 9.5-9.8/10 (marginal) |
| **Quality: Magic items** | 7.5/10 | 8.5-9.0/10 (significant) |
| **Quality: Tables** | 6.0/10 (1156 broken) | 9.0/10 (estimate) |
| **Setup complexity** | Simple | Requires API key configuration |

### Recommendation: Hybrid Approach

**Current optimal workflow:**
1. **Use marker without LLM** for initial conversion (~18 sec/page, free)
2. **Regex parsing** for stat blocks (9.5/10 quality, sufficient)
3. **Regex parsing** for magic items baseline (7.5/10 quality)
4. **Claude post-processing** for specific problem areas:
   - Merge split D6 tables (known locations)
   - Fix broken item lookup tables (1156 instances)
   - Extract type lines from unknown items (74 items)
   - Clean description boundaries

**Why this is better than marker LLM mode:**
- **Targeted:** Only use LLM on actual problem areas, not every page
- **Cost-effective:** ~74 items × $0.01 = $0.74 vs entire PDF × $0.10-0.30
- **Faster:** Bulk conversion remains fast, only slow down for edge cases
- **More control:** Can iterate on prompts for specific issues
- **Better results:** Can use stronger models (Opus) for hard cases vs marker's default

**When marker LLM mode might be worth it:**
- PDFs with >50% broken tables (VaultOfMagic has many)
- When converting hundreds of similar PDFs (setup cost amortized)
- When table quality is critical and manual/post-processing isn't feasible

### Current Blocker

marker expects `claude_api_key` environment variable (non-standard), not `ANTHROPIC_API_KEY`. Would need to either:
1. Fork marker and modify API key handling
2. Set `export claude_api_key=$ANTHROPIC_API_KEY`
3. Wait for marker to support standard env vars

Given our hybrid approach works well (9.5/10 for stat blocks, 7.5/10 for items with clear path to 9.0/10), pursuing marker LLM mode is **low priority**.
