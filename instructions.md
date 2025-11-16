# TTRPG PDF to Markdown Conversion - Project Notes

## Project Goal

Convert TTRPG PDFs to Markdown for use in LLM context windows. PDFs are clunky and consume context fast; Markdown is compact, searchable, and better for downstream AI conversations.

## Key Requirements

- **Output format**: Markdown
- **Use case**: Searchable text corpus for AI conversations
- **Volume**: 5-500 PDFs (test/toy project, scale if successful)
- **Consistency**: Not critical initially - "consistent within a PDF" is fine, can smooth out later
- **Important elements**: Stat blocks, sidebars, structured tables (common in TTRPGs)

## Recommended Approach: Incremental Complexity

### Phase 1: Baseline with Marker

Use **marker** - open source Python tool specifically designed for PDF → Markdown conversion.

**Installation:**
```bash
pip install marker-pdf
```

**Usage (Command Line):**
```bash
marker_single /path/to/ttrpg.pdf /output/dir --batch_multiplier 2
```

**Usage (Python):**
```python
from marker.convert import convert_single_pdf
from marker.models import load_all_models

models = load_all_models()  # Downloads models first time
full_text, images, out_meta = convert_single_pdf(
    "your_book.pdf",
	    models,
		    max_pages=None
			)

with open("output.md", "w") as f:
    f.write(full_text)
	```

	**Strengths:**
	- Handles complex layouts, multi-column text, tables
	- GPU-optional (faster with, works without)
	- Good at preserving structure and sidebars
	- Designed specifically for this use case

	**Weaknesses:**
	- May struggle with complex nested tables
	- Highly stylized stat blocks might need cleanup

	**Quality Check:**
	Open markdown side-by-side with original PDF and check:
	- Are stat blocks readable?
	- Did tables survive?
	- Are sidebars marked/preserved?
	- Did multi-column layouts get mangled?

### Phase 2: LLM-Assisted Cleanup (If Needed)

If marker output needs help, add post-processing with Claude:

```python
# Split markdown into chunks (by section/page)
# Send to Claude: "Clean up this stat block, make it consistent markdown"
# Reassemble
```

This is "agentic-lite" - LLM-assisted cleanup without full autonomy.

### Phase 3: Scale to Hundreds (If Warranted)

Build proper pipeline:
- Batch processing
- Quality metrics (% pages with tables, extraction confidence)
- PostgreSQL tracking: PDF → sections → validation status
- Vision model passes for pages marker struggles with

## Alternative Tools (For Reference)

- **pymupdf4llm**: Lighter weight, PDF → Markdown for LLMs specifically, less robust with complex layouts
- **docling**: IBM's academic PDF tool, heavyweight but thorough
- **Traditional**: pdfplumber, pymupdf, camelot (table-focused)
- **ML-based**: nougat (complex layouts)

## Why Agentic Workflows Make Sense Here

TTRPG PDFs have characteristics that benefit from LLM understanding:
- Stat blocks have semantic structure varying by system/edition
- Sidebars need context ("rule variant" vs "example")
- Consistent formatting goals (all stat blocks → same markdown structure)
- Vision LLMs understand "this is a monster stat block" vs "spell description"

## Immediate Next Step

Test marker on 3-5 representative TTRPG PDFs, evaluate output quality, decide if Phase 2 cleanup is needed.

## Tech Stack Context

- **Database**: PostgreSQL
- **Language**: Python
- **Preference**: Ask clarifying questions before implementation
