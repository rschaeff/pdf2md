# PDF to Markdown Converter

Convert PDFs to clean, searchable Markdown optimized for LLM context windows. Tested on complex TTRPG documents with multi-column layouts, tables, stat blocks, and sidebars.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Convert a PDF (recommended: pymupdf4llm - fastest, highest quality)
python src/convert_pymupdf4llm.py docs/example.pdf outputs/pymupdf4llm

# Or use the CLI wrapper
python -c "import pymupdf4llm; print(pymupdf4llm.to_markdown('docs/example.pdf'))" > output.md
```

## Benchmark Results

After comprehensive testing on 368-page TTRPG PDF with agentic validation:

| Tool | Quality | Speed (368 pages) | Setup | Recommendation |
|------|---------|-------------------|-------|----------------|
| **pymupdf4llm** | **7.5/10** | **<10 sec** | None | **✓ PRIMARY - Use for all conversions** |
| marker-pdf | 6.8/10 | ~90 min | 4-5GB models | Fallback for complex tables |
| docling | 6.6/10 | 39 min | OCR engines | Not recommended |

**Winner: pymupdf4llm**
- 500x faster than marker
- Best text accuracy (fewest OCR errors)
- Best structure preservation (9/10)
- Zero setup required

See `benchmarks/final_3way_comparison.md` for detailed analysis.

## Project Structure

```
pdf2md/
├── docs/                   # Sample PDFs for testing
├── outputs/                # Conversion outputs (gitignored)
│   ├── marker/            # marker-pdf outputs
│   ├── pymupdf4llm/       # pymupdf4llm outputs
│   └── docling/           # docling outputs
├── ground_truth/          # Annotation templates for validation
├── benchmarks/            # Benchmark results and comparisons
├── src/                   # Source code
│   ├── convert_marker.py         # marker-pdf wrapper
│   ├── convert_pymupdf4llm.py    # pymupdf4llm wrapper (recommended)
│   ├── convert_docling.py        # docling wrapper
│   ├── agentic_validator.py      # Claude vision-based validator
│   ├── batch_validate.py         # Batch validation runner
│   ├── create_ground_truth.py    # Page extraction for validation
│   └── run_all_conversions.py    # Batch conversion runner
├── evaluation_criteria.md # Scoring methodology
└── CLAUDE.md              # Detailed project guidance
```

## Conversion Tools

### pymupdf4llm (Recommended)

**Best for:** All general-purpose conversions

```bash
python src/convert_pymupdf4llm.py docs/example.pdf outputs/pymupdf4llm
```

**Strengths:**
- Fastest: <0.03 sec/page
- Highest quality: 7.5/10 overall score
- Best text accuracy: fewest OCR errors
- Best structure: excellent heading hierarchy (9/10)
- Zero setup: no model downloads
- Minimal resources: low RAM/CPU usage

**Limitations:**
- Weaker sidebar detection (6/10) - present but not visually distinguished
- No special callout formatting

### marker-pdf (Fallback)

**Best for:** Documents with complex tables requiring perfect structure

```bash
marker_single docs/example.pdf --output_dir outputs/marker
```

**Strengths:**
- Better sidebar detection (7/10)
- Excellent table preservation (8/10)
- Good structure (8/10)

**Limitations:**
- Slower: ~15 sec/page
- More OCR errors: 'difcult', 'Atack', 'Profciency'
- Poorer layout handling (5/10)
- First-run: 4-5GB model downloads

### docling (Not Recommended)

**Use only if:** marker and pymupdf4llm both fail completely

```bash
python src/convert_docling.py docs/example.pdf outputs/docling
```

**Issues:**
- Slowest: ~6 sec/page (39 min for 368 pages)
- OCR quality issues even with proper configuration
- Worst layout handling (4/10)
- High resource usage: 10GB RAM, 380% CPU

## Validation

### Agentic Validation (Claude Vision API)

Compares PDF page images with markdown output across 7 dimensions:

```bash
export ANTHROPIC_API_KEY="your-key"
python src/agentic_validator.py ground_truth/images/example_page_005.png outputs/pymupdf4llm/example.md
```

**Scoring categories (0-10):**
- Body text accuracy
- Table preservation
- Caption detection
- Sidebar/callout detection
- Reference extraction
- Layout preservation
- Structural elements

**Cost:** ~$0.02-0.03 per page validation

### Batch Validation

```bash
python src/batch_validate.py
```

Generates:
- Individual validation results: `benchmarks/*_validation.json`
- Comparison reports: `benchmarks/*_comparison.md`

### Creating Ground Truth Annotations

```bash
# Auto-select representative pages
python src/create_ground_truth.py docs/example.pdf --suggest

# Or specify pages manually
python src/create_ground_truth.py docs/example.pdf 5,23,47
```

Creates:
- Annotation JSON template in `ground_truth/`
- Page images in `ground_truth/images/`

## Recommended Workflow

```python
# 1. Convert with pymupdf4llm (fast, high quality)
python src/convert_pymupdf4llm.py docs/example.pdf outputs/pymupdf4llm

# 2. Validate sample pages
python src/create_ground_truth.py docs/example.pdf --suggest
python src/agentic_validator.py ground_truth/images/example_page_005.png outputs/pymupdf4llm/example.md

# 3. If tables/sidebars score low (<6), re-run with marker
marker_single docs/example.pdf --output_dir outputs/marker --page_range "5,23,47"

# 4. Post-process OCR errors (optional)
# Use dictionary-based spell checking or LLM-based cleanup
```

## Tech Stack

- **Language:** Python 3.11
- **Conda Environment:** pdf2md
- **PDF Processing:** pymupdf4llm (primary), marker-pdf (fallback), docling (deprecated)
- **Validation:** Claude Sonnet 4 vision API
- **Database:** PostgreSQL (deferred to Phase 3)

## Performance Comparison

| PDF Size | pymupdf4llm | marker (est) | docling |
|----------|-------------|--------------|---------|
| 368 pages | <10 sec | ~90 min | 39 min |
| Per page | <0.03 sec | ~15 sec | ~6 sec |
| 10 PDFs (3680 pages) | **<2 min** | ~15 hours | ~6.5 hours |
| 100 PDFs (36,800 pages) | **<15 min** | ~6 days | ~2.7 days |

**Scalability winner:** pymupdf4llm enables batch processing hundreds of PDFs in minutes vs days.

## Sample Data

Test PDFs in `docs/`:
- Beastheart and Monstrous Companions - Color.pdf (368 pages, 43MB)
- DB_Rules_v2.pdf (116 pages, 19MB)
- VaultOfMagic-5E.pdf
- Dragonix_Deadly_Denizens_Volume_I_v1.03.pdf

All are TTRPG documents chosen for complex layouts (multi-column, stat blocks, sidebars, tables).

## Key Findings

### Critical Validation Lesson

**Initial Error:** First validation incorrectly scored pymupdf4llm as 1.0/10 due to methodology error - we compared page 5 image to the beginning of the full markdown file (credits page).

**Corrected Approach:** Extract relevant page sections before validation:
```bash
# WRONG
validate_page(page5_image, full_markdown_file)

# CORRECT
sed -n '366,550p' full_markdown_file > page5_section.md
validate_page(page5_image, page5_section.md)
```

**Result:** True score was 7.5/10 (highest of all tools).

### docling OCR Configuration

**Issue:** Docling defaulted to Chinese OCR models (ch_PP-OCRv4) causing severe corruption.

**Fix:** Force English OCR engine:
```python
from docling.datamodel.pipeline_options import EasyOcrOptions
pipeline_options.ocr_options = EasyOcrOptions(lang=["en"])
```

**Result:** Improved but still slower and lower quality than pymupdf4llm.

## Next Steps

1. ✓ Adopt pymupdf4llm as primary conversion tool
2. ✓ Implement validation workflow with page extraction
3. Build OCR post-processing pipeline (spell-check, pattern fixes)
4. Test on remaining PDFs (VaultOfMagic, Dragonix) to confirm consistency
5. Consider marker fallback for edge cases with complex tables

## More Information

See `CLAUDE.md` for detailed architecture, development principles, and complete usage instructions.
