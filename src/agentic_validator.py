#!/usr/bin/env python3
"""
Agentic validator using Claude vision API to score PDF to Markdown conversion quality
"""

import os
import sys
import json
import base64
from pathlib import Path
from typing import Dict, List, Optional
import anthropic
from dotenv import load_dotenv

load_dotenv()


class AgenticValidator:
    """
    Vision-based validator that compares PDF pages with markdown output
    and provides scoring and diagnostic feedback
    """

    def __init__(self, api_key: str = None, model: str = "claude-sonnet-4-20250514"):
        """
        Initialize validator with Claude API

        Args:
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
            model: Claude model to use (default: claude-3-5-sonnet-20240620)
        """
        self.client = anthropic.Anthropic(api_key=api_key or os.getenv("ANTHROPIC_API_KEY"))
        self.model = model

    def encode_image(self, image_path: str) -> tuple[str, str]:
        """Encode image to base64 and detect media type, compressing if needed"""
        from PIL import Image
        import io

        # Claude's limit is 5MB for base64 encoded images
        MAX_SIZE_BYTES = 5 * 1024 * 1024

        # Load image
        img = Image.open(image_path)

        # Detect media type from extension
        ext = Path(image_path).suffix.lower()
        media_types = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.webp': 'image/webp'
        }
        media_type = media_types.get(ext, 'image/png')

        # Convert to JPEG for compression (if not already)
        if img.mode in ('RGBA', 'LA', 'P'):
            # Convert transparency to white background
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
            img = background
        elif img.mode != 'RGB':
            img = img.convert('RGB')

        # Try progressively lower quality settings
        quality = 95
        while quality >= 50:
            buffer = io.BytesIO()
            img.save(buffer, format='JPEG', quality=quality, optimize=True)
            buffer.seek(0)
            image_bytes = buffer.read()
            image_data = base64.standard_b64encode(image_bytes).decode('utf-8')

            # Check if it fits
            if len(image_data) <= MAX_SIZE_BYTES:
                return image_data, 'image/jpeg'

            quality -= 5

        # If still too large, resize the image
        scale = 0.9
        while scale >= 0.3:
            new_size = (int(img.width * scale), int(img.height * scale))
            resized = img.resize(new_size, Image.Resampling.LANCZOS)

            buffer = io.BytesIO()
            resized.save(buffer, format='JPEG', quality=85, optimize=True)
            buffer.seek(0)
            image_bytes = buffer.read()
            image_data = base64.standard_b64encode(image_bytes).decode('utf-8')

            if len(image_data) <= MAX_SIZE_BYTES:
                return image_data, 'image/jpeg'

            scale -= 0.1

        # Last resort: use the smallest version
        return image_data, 'image/jpeg'

    def validate_page(
        self,
        pdf_image_path: str,
        markdown_text: str,
        ground_truth: Optional[dict] = None,
        page_number: int = None
    ) -> dict:
        """
        Validate a single page conversion

        Args:
            pdf_image_path: Path to PNG/JPG of the PDF page
            markdown_text: The markdown conversion of this page
            ground_truth: Optional ground truth annotations for this page
            page_number: Optional page number for reference

        Returns:
            dict with scores, analysis, and suggestions
        """
        image_data, media_type = self.encode_image(pdf_image_path)

        # Build the validation prompt
        prompt = self._build_validation_prompt(markdown_text, ground_truth, page_number)

        # Call Claude with vision
        message = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": image_data,
                            },
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ],
                }
            ],
        )

        # Parse the response
        response_text = message.content[0].text
        return self._parse_validation_response(response_text, page_number)

    def _build_validation_prompt(
        self,
        markdown_text: str,
        ground_truth: Optional[dict],
        page_number: Optional[int]
    ) -> str:
        """Build the prompt for validation"""

        page_ref = f" (Page {page_number})" if page_number is not None else ""

        prompt = f"""You are a PDF to Markdown conversion quality validator{page_ref}.

I will show you:
1. An image of the original PDF page
2. The markdown conversion of that page

Your task is to analyze the conversion quality and provide structured feedback.

## Markdown Output:
```markdown
{markdown_text}
```

## Evaluation Criteria:

Analyze and score (0-10) each of the following:

1. **Body Text Accuracy** (0-10): Is the main narrative/paragraph text correctly extracted?
   - 10: All body text extracted perfectly, proper formatting
   - 5: Most text extracted but some formatting issues
   - 0: Body text missing or completely garbled

2. **Table Preservation** (0-10): Are tables correctly converted?
   - 10: All tables present with correct structure (rows, columns, alignment)
   - 5: Tables present but structure partially damaged
   - 0: Tables missing or rendered as plain text
   - N/A if no tables on page

3. **Caption Detection** (0-10): Are table/figure captions identified and labeled?
   - 10: All captions correctly identified and associated
   - 5: Some captions found but not properly labeled
   - 0: Captions missing or merged with body text
   - N/A if no captions on page

4. **Sidebar/Callout Detection** (0-10): Are sidebars/callouts distinguished from body text?
   - 10: All sidebars correctly identified and marked
   - 5: Sidebars extracted but not clearly marked
   - 0: Sidebars missing or merged with body text
   - N/A if no sidebars on page

5. **Reference/Citation Extraction** (0-10): Are references/citations correctly extracted?
   - 10: All references present and properly formatted
   - 5: References present but formatting issues
   - 0: References missing or garbled
   - N/A if no references on page

6. **Layout Preservation** (0-10): Is the reading order correct (especially for multi-column layouts)?
   - 10: Perfect reading order, multi-column handled correctly
   - 5: Mostly correct but some ordering issues
   - 0: Text scrambled, columns mixed together

7. **Structural Elements** (0-10): Are headings, lists, and other structure preserved?
   - 10: All headings and lists correctly formatted
   - 5: Some structural elements preserved
   - 0: No structural preservation

## Output Format:

Provide your analysis as a JSON object with this structure:

```json
{{
  "scores": {{
    "body_text": <score or "N/A">,
    "tables": <score or "N/A">,
    "captions": <score or "N/A">,
    "sidebars": <score or "N/A">,
    "references": <score or "N/A">,
    "layout": <score>,
    "structure": <score>
  }},
  "overall_score": <average of applicable scores>,
  "element_inventory": {{
    "tables_in_pdf": <count>,
    "tables_in_markdown": <count>,
    "sidebars_in_pdf": <count>,
    "sidebars_in_markdown": <count>,
    "multi_column": <true/false>,
    "has_images": <true/false>,
    "has_statblocks": <true/false>
  }},
  "issues": [
    "Brief description of issue 1",
    "Brief description of issue 2"
  ],
  "strengths": [
    "What was done well"
  ],
  "suggestions": [
    "Specific suggestion for improvement"
  ]
}}
```

"""

        if ground_truth:
            prompt += f"""
## Ground Truth Reference:

The annotator noted these elements on this page:
```json
{json.dumps(ground_truth, indent=2)}
```

Use this to verify your element counts and expected content.
"""

        prompt += """
Be specific in your analysis. If you notice that a table lost its structure, explain exactly what happened (e.g., "3-column table rendered as plain text list"). If you see that sidebars weren't marked, suggest how they could be better distinguished.

Output ONLY the JSON object, no other text.
"""

        return prompt

    def _parse_validation_response(self, response_text: str, page_number: Optional[int]) -> dict:
        """Parse Claude's validation response"""
        try:
            # Extract JSON from response (Claude sometimes wraps it in markdown)
            if "```json" in response_text:
                start = response_text.find("```json") + 7
                end = response_text.find("```", start)
                json_text = response_text[start:end].strip()
            elif "```" in response_text:
                start = response_text.find("```") + 3
                end = response_text.find("```", start)
                json_text = response_text[start:end].strip()
            else:
                json_text = response_text.strip()

            result = json.loads(json_text)

            # Add metadata
            result["page_number"] = page_number
            result["validation_timestamp"] = __import__('datetime').datetime.now().isoformat()

            return result

        except json.JSONDecodeError as e:
            return {
                "page_number": page_number,
                "error": f"Failed to parse validation response: {e}",
                "raw_response": response_text,
                "scores": {},
                "overall_score": 0
            }

    def validate_multiple_pages(
        self,
        page_validations: List[dict]
    ) -> dict:
        """
        Aggregate validation results across multiple pages

        Args:
            page_validations: List of dicts with 'pdf_image_path', 'markdown_text',
                            'ground_truth' (optional), 'page_number'

        Returns:
            dict with aggregated scores and analysis
        """
        results = []

        for i, page_val in enumerate(page_validations):
            print(f"Validating page {i+1}/{len(page_validations)}...")

            result = self.validate_page(
                pdf_image_path=page_val['pdf_image_path'],
                markdown_text=page_val['markdown_text'],
                ground_truth=page_val.get('ground_truth'),
                page_number=page_val.get('page_number')
            )

            results.append(result)

        # Aggregate scores
        aggregated = self._aggregate_results(results)

        return aggregated

    def _aggregate_results(self, results: List[dict]) -> dict:
        """Aggregate scores across multiple page validations"""

        all_scores = {
            'body_text': [],
            'tables': [],
            'captions': [],
            'sidebars': [],
            'references': [],
            'layout': [],
            'structure': []
        }

        all_issues = []
        all_strengths = []
        all_suggestions = []

        for result in results:
            if 'error' in result:
                continue

            scores = result.get('scores', {})
            for key in all_scores:
                if key in scores and scores[key] != "N/A":
                    all_scores[key].append(scores[key])

            all_issues.extend(result.get('issues', []))
            all_strengths.extend(result.get('strengths', []))
            all_suggestions.extend(result.get('suggestions', []))

        # Calculate averages
        avg_scores = {}
        for key, values in all_scores.items():
            if values:
                avg_scores[key] = round(sum(values) / len(values), 2)
            else:
                avg_scores[key] = "N/A"

        # Calculate overall score
        applicable_scores = [v for v in avg_scores.values() if v != "N/A"]
        overall_score = round(sum(applicable_scores) / len(applicable_scores), 2) if applicable_scores else 0

        return {
            "average_scores": avg_scores,
            "overall_score": overall_score,
            "page_results": results,
            "summary": {
                "total_pages_validated": len(results),
                "common_issues": self._identify_common_patterns(all_issues),
                "key_strengths": self._identify_common_patterns(all_strengths),
                "improvement_suggestions": self._identify_common_patterns(all_suggestions)
            }
        }

    def _identify_common_patterns(self, items: List[str]) -> List[str]:
        """Identify common patterns in issues/strengths/suggestions"""
        # Simple frequency-based approach
        from collections import Counter

        if not items:
            return []

        # Count occurrences
        counter = Counter(items)

        # Return top 5 most common, or all if fewer
        return [item for item, count in counter.most_common(5)]

    def generate_comparison_report(
        self,
        approach_results: Dict[str, dict]
    ) -> str:
        """
        Generate a markdown report comparing multiple approaches

        Args:
            approach_results: Dict mapping approach name -> aggregated validation results

        Returns:
            Markdown-formatted comparison report
        """

        report = "# PDF to Markdown Conversion Comparison Report\n\n"

        # Overall scores table
        report += "## Overall Scores\n\n"
        report += "| Approach | Overall Score | Body Text | Tables | Layout | Structure |\n"
        report += "|----------|--------------|-----------|--------|--------|----------|\n"

        for approach, results in approach_results.items():
            scores = results.get('average_scores', {})
            report += f"| {approach} | {results.get('overall_score', 0)} | "
            report += f"{scores.get('body_text', 'N/A')} | "
            report += f"{scores.get('tables', 'N/A')} | "
            report += f"{scores.get('layout', 'N/A')} | "
            report += f"{scores.get('structure', 'N/A')} |\n"

        # Detailed analysis per approach
        for approach, results in approach_results.items():
            report += f"\n## {approach}\n\n"

            summary = results.get('summary', {})

            if summary.get('key_strengths'):
                report += "**Strengths:**\n"
                for strength in summary['key_strengths']:
                    report += f"- {strength}\n"
                report += "\n"

            if summary.get('common_issues'):
                report += "**Issues:**\n"
                for issue in summary['common_issues']:
                    report += f"- {issue}\n"
                report += "\n"

            if summary.get('improvement_suggestions'):
                report += "**Suggestions:**\n"
                for suggestion in summary['improvement_suggestions']:
                    report += f"- {suggestion}\n"
                report += "\n"

        # Recommendation
        report += "## Recommendation\n\n"

        # Find best overall score
        best_approach = max(approach_results.items(), key=lambda x: x[1].get('overall_score', 0))

        report += f"**Best Overall:** {best_approach[0]} (score: {best_approach[1].get('overall_score', 0)})\n\n"

        return report


def main():
    """Test the agentic validator"""
    if len(sys.argv) < 3:
        print("Usage: python agentic_validator.py <pdf_image> <markdown_file>")
        sys.exit(1)

    pdf_image = sys.argv[1]
    markdown_file = sys.argv[2]

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY environment variable not set")
        sys.exit(1)

    with open(markdown_file, 'r', encoding='utf-8') as f:
        markdown_text = f.read()

    validator = AgenticValidator()
    print(f"Validating conversion...")
    result = validator.validate_page(pdf_image, markdown_text)

    print("\nValidation Result:")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
