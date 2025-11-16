# PDF to Markdown Evaluation Criteria

## Automated Metrics (Non-token based)

### 1. Structural Integrity
- **Markdown validity**: Does output parse as valid markdown?
- **Table syntax**: Are markdown tables well-formed (consistent column counts)?
- **Heading hierarchy**: Logical structure (no H1 → H4 jumps)?

### 2. Element Detection (Heuristic)
- **Table detection**: Count of markdown tables (compare to PDF page visual scan)
- **List detection**: Bullet/numbered lists identified
- **Code block detection**: Inline code or fenced blocks (for stat blocks)
- **Reference patterns**: Lines matching citation formats (e.g., `[1]`, `Author (Year)`)

### 3. Layout Metrics
- **Page coverage**: Estimated % of PDF text extracted
- **Text density**: Character count per page (detect missing content)
- **Multi-column handling**: Check for scrambled text (heuristic: out-of-order sentences)

## Agentic Validation (Token-based, selective)

### 4. Element Classification Accuracy
Agent receives: PDF page image + corresponding markdown section

Agent scores (0-10):
- **Body text accuracy**: Main narrative/paragraph text correctly extracted
- **Table preservation**: Structure maintained (rows, columns, alignment)
- **Caption detection**: Table/figure captions identified and labeled
- **Reference extraction**: Bibliography/citations distinguished from body
- **Sidebar detection**: Boxed/highlighted content marked separately

### 5. Semantic Quality
- **Stat block integrity**: TTRPG-specific structured data preserved
- **Reading order**: Multi-column layouts linearized correctly
- **Context preservation**: Related elements (table + caption) stay together

## Scoring System

### Per-page score (0-100):
- Structural integrity: 20 points
- Element detection accuracy: 40 points (8 points per element type)
- Semantic quality: 40 points

### Overall PDF score:
- Average per-page scores
- Flag pages with score < 60 as "problematic"
- Report element-specific weaknesses

## Ground Truth Format

For each annotated page, create JSON:
```json
{
  "page": 5,
  "elements": [
    {"type": "body", "start_line": 1, "end_line": 12, "text_sample": "..."},
    {"type": "table", "start_line": 13, "end_line": 25, "caption": "Monster CR Table"},
    {"type": "sidebar", "start_line": 26, "end_line": 30, "title": "Optional Rule"}
  ],
  "expected_tables": 2,
  "expected_references": 0,
  "multi_column": true
}
```

## Agentic Validator Role

The agent doesn't just score - it can:
1. **Validate**: Compare output against PDF + ground truth
2. **Diagnose**: "Table on page 5 lost column structure"
3. **Suggest**: "Try increasing `--table-threshold` parameter"
4. **Refine**: Re-run traditional tools with adjusted parameters

This creates a feedback loop: traditional tool → agent validates → agent suggests improvements → re-run tool.
