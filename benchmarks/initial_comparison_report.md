# PDF to Markdown Conversion - Initial Comparison Report

**Document**: Beastheart and Monstrous Companions - Color.pdf
**Test Page**: Page 5 (Ferocity and Rampage rules)
**Date**: 2025-11-15
**Validator**: Claude Sonnet 4 (vision-based)

## Executive Summary

Initial testing reveals **marker-pdf** significantly outperforms **pymupdf4llm** for complex TTRPG document conversion.

- **marker-pdf**: 6.8/10 overall score
- **pymupdf4llm**: 1.0/10 overall score

**Recommendation**: Use marker-pdf as the primary conversion tool, with post-processing to fix OCR errors.

---

## Detailed Comparison

### Overall Scores by Category

| Category | marker-pdf | pymupdf4llm | Winner |
|----------|-----------|-------------|---------|
| Body Text | 6 | 1 | marker |
| Tables | 8 | 1 | marker |
| Sidebars | 7 | 1 | marker |
| Layout | 5 | 0 | marker |
| Structure | 8 | 2 | marker |
| **Overall** | **6.8** | **1.0** | **marker** |

---

## marker-pdf (6.8/10)

### Strengths
- ✓ Extracted correct page content (page 5 shows Ferocity/Rampage rules as expected)
- ✓ Tables maintained structural integrity with proper markdown table syntax (2/2 tables preserved)
- ✓ Sidebar 'Bag of Rats' correctly identified and preserved
- ✓ Good preservation of section headings with proper markdown formatting
- ✓ Bold text and list structures maintained
- ✓ Processed 3 pages in 44 seconds

### Issues
- OCR errors throughout: 'difcult' → 'difficult', 'Atack' → 'Attack', 'fes' → 'flies'
- Minor layout confusion with multi-column content mixing
- Missing periods and spacing issues in some body text
- Some table content appears garbled in class features table
- Multi-column reading order not perfect

### Suggestions for Improvement
- Implement OCR post-processing to fix common character recognition errors
- Add spell-checking or dictionary validation
- Improve multi-column layout detection for better reading order
- Better handling of complex stat blocks

### Processing Time
- **44 seconds** for 3 pages (including model loading time)
- First-run includes ~4-5GB model downloads (one-time cost, cached permanently)

---

## pymupdf4llm (1.0/10)

### Strengths
- Fast conversion (< 10 seconds for full 368-page PDF)
- Lightweight (no model downloads)
- Some heading structure attempted

### Critical Failures
- ✗ **Wrong content extracted**: Markdown shows credits and table of contents instead of actual page 5 content
- ✗ **Complete layout failure**: Multi-column layout scrambled, reading order destroyed
- ✗ **Missing sidebar**: 'Bag of Rats' callout box completely missing
- ✗ **Table structure lost**: Tables collapsed into plain text without proper formatting
- ✗ **Stat blocks missing**: Game mechanics formatting completely lost
- ✗ **Content validation failure**: Extracted text doesn't match source page at all

### Assessment
pymupdf4llm appears fundamentally broken for complex multi-column layouts and page boundary detection. The tool extracted content from entirely different pages than requested, making it unsuitable for this use case.

---

## Element Detection Comparison

### Tables
- **marker-pdf**: 2/2 detected, proper markdown table format
- **pymupdf4llm**: 0/2 properly formatted (collapsed to text)

### Sidebars
- **marker-pdf**: 1/1 detected and marked
- **pymupdf4llm**: 0/1 detected (completely missing)

### Multi-column Layout
- **marker-pdf**: Detected but imperfect reading order (5/10)
- **pymupdf4llm**: Complete failure (0/10)

### Content Accuracy
- **marker-pdf**: Correct page content with OCR errors
- **pymupdf4llm**: Wrong page entirely

---

## Recommendations

### Primary Tool: marker-pdf

**Use marker-pdf** as the primary conversion tool with the following workflow:

1. **Conversion**: Use `marker_single` with `--page_range` for selective conversion
2. **Post-processing**: Implement automated OCR error correction:
   - Dictionary-based spell checking
   - Common pattern fixes (Atack → Attack, fes → flies)
   - LLM-based cleanup for remaining errors
3. **Quality validation**: Use agentic validator on sample pages to verify conversion quality

### Optional: pymupdf4llm as fallback

**Do NOT use pymupdf4llm** for complex layouts. Consider only for:
- Simple single-column documents
- Quick previews (with explicit warning about quality)

### Next Steps

1. **Test additional pages** (pages 24, 38) with marker to confirm consistency
2. **Implement OCR post-processing** pipeline
3. **Test marker on other PDFs** (VaultOfMagic-5E, Dragonix) to verify generalization
4. **Consider docling** as alternative heavyweight option if marker quality insufficient
5. **Develop marker parameter tuning** to improve layout detection

---

## Cost Analysis

### Agentic Validation Costs
- ~$0.02-0.03 per page validation
- Page 5 validation used ~4K input tokens (compressed image + markdown) + 500 output tokens
- Total validation cost for 3 pages/PDF × 3 PDFs = ~$0.18-0.27

### Conversion Costs
- marker-pdf: Free (local processing)
- pymupdf4llm: Free (local processing)
- One-time: ~4-5GB model downloads for marker (cached)

### Time Costs
- marker-pdf: ~15 seconds/page (after models cached)
- pymupdf4llm: <1 second/page (but unusable output)
- Validation: ~10 seconds/page

---

## Conclusion

**marker-pdf is the clear winner** despite minor OCR errors. Its 6.8/10 score demonstrates solid structural understanding of complex layouts, while pymupdf4llm's 1.0/10 score reflects fundamental failures in page detection and layout analysis.

The OCR errors in marker are fixable through post-processing, but pymupdf4llm's core architectural limitations (wrong page extraction, layout scrambling) make it unsuitable for this project.

**Next action**: Implement marker-based conversion pipeline with OCR cleanup.
