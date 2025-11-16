# Ground Truth Annotations

This directory contains manual annotations for validation.

## Format

Each PDF gets a JSON file with annotations for representative pages:

```json
{
  "pdf_name": "example.pdf",
  "total_pages": 100,
  "annotated_pages": [5, 23, 47],
  "annotations": [
    {
      "page": 5,
      "elements": [
        {
          "type": "body",
          "description": "Main text describing combat rules",
          "expected_in_markdown": true
        },
        {
          "type": "table",
          "description": "Weapon damage table, 3 columns x 10 rows",
          "caption": "Table 2.1: Weapon Properties",
          "expected_in_markdown": true
        },
        {
          "type": "sidebar",
          "description": "Optional rule: Dual Wielding",
          "expected_in_markdown": true,
          "should_be_marked": true
        }
      ],
      "layout": {
        "multi_column": true,
        "columns": 2,
        "has_images": false
      }
    }
  ]
}
```

## Element Types

- **body**: Main narrative/paragraph text
- **table**: Structured tabular data
- **caption**: Table or figure caption
- **reference**: Citation or bibliography entry
- **sidebar**: Boxed/highlighted supplementary content
- **statblock**: TTRPG-specific structured data (monster stats, spells, etc.)
- **list**: Bulleted or numbered list
- **heading**: Section heading

## Annotation Guidelines

1. Choose 2-3 representative pages from each PDF:
   - One "simple" page (mostly body text)
   - One "complex" page (tables, sidebars, multi-column)
   - One "edge case" page (unusual layout, dense tables)

2. For each page, note:
   - What element types are present
   - Expected markdown representation
   - Special considerations (e.g., "table spans multiple columns")

3. Don't annotate exhaustively - just enough to validate conversion quality
