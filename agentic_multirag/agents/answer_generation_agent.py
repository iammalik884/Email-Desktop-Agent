import json
import logging
import re
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import anthropic

logger = logging.getLogger(__name__)

@dataclass
class GeneratedAnswer:
    answer_text: str
    citations: List[Dict[str, Any]] = field(default_factory=list)
    confidence: float = 0.0
    answer_type: str = "factual"
    sections: Dict[str, str] = field(default_factory=dict)


class AnswerGenerationAgent:
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6"):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def generate(self, query: str, reasoning_result) -> GeneratedAnswer:
        """Generate a comprehensive answer using Claude based on reasoning results."""

        # Build the evidence context from reasoning result
        synthesized = getattr(reasoning_result, "synthesized_evidence", "") or ""
        key_findings = getattr(reasoning_result, "key_findings", []) or []

        findings_text = ""
        if key_findings:
            findings_text = "\n".join(
                f"- {f}" if isinstance(f, str) else f"- {f}"
                for f in key_findings
            )

        system_prompt = (
            "You are a research assistant specializing in generating comprehensive, "
            "well-structured answers from synthesized academic evidence. "
            "Your answers should be accurate, cite sources explicitly, and be organized clearly. "
            "Always structure your response with clearly labeled sections."
        )

        user_prompt = f"""Based on the following synthesized research evidence, answer this query comprehensively.

QUERY: {query}

SYNTHESIZED EVIDENCE:
{synthesized}

KEY FINDINGS:
{findings_text if findings_text else "No specific key findings provided."}

Please provide a structured answer with EXACTLY these four sections, each on its own line with the label followed by a colon and the content:

DIRECT_ANSWER: A concise, direct answer to the query (2-4 sentences).

SUPPORTING_EVIDENCE: Detailed evidence and reasoning supporting the answer, drawing from the synthesized evidence above. Include specific details, data points, and explanations.

SOURCE_CITATIONS: List each paper or source referenced in the evidence, formatted as: [Paper/Source Name]: specific claim or finding it supports. List one per line.

LIMITATIONS: Any caveats, limitations of the evidence, gaps in knowledge, or areas of uncertainty relevant to this answer.

After the four sections, on a new line provide:
CONFIDENCE: A number between 0.0 and 1.0 representing your confidence in this answer based on the quality and completeness of the evidence.
ANSWER_TYPE: One of: factual, analytical, comparative, explanatory, or speculative."""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )

            response_text = ""
            for block in response.content:
                if block.type == "text":
                    response_text = block.text
                    break

            return self._parse_response(response_text, query, synthesized)

        except anthropic.APIError as e:
            logger.error("Claude API error during answer generation: %s", e)
            return self._fallback_answer(query, synthesized, key_findings)

    def _parse_response(self, response_text: str, query: str, synthesized: str) -> GeneratedAnswer:
        """Parse Claude's structured response into a GeneratedAnswer."""

        sections: Dict[str, str] = {}
        confidence = 0.7
        answer_type = "factual"

        # Extract each section using regex — handles multi-line content
        section_patterns = {
            "direct_answer": r"DIRECT_ANSWER:\s*(.*?)(?=\n(?:SUPPORTING_EVIDENCE|SOURCE_CITATIONS|LIMITATIONS|CONFIDENCE|ANSWER_TYPE):|$)",
            "supporting_evidence": r"SUPPORTING_EVIDENCE:\s*(.*?)(?=\n(?:SOURCE_CITATIONS|LIMITATIONS|CONFIDENCE|ANSWER_TYPE):|$)",
            "source_citations": r"SOURCE_CITATIONS:\s*(.*?)(?=\n(?:LIMITATIONS|CONFIDENCE|ANSWER_TYPE):|$)",
            "limitations": r"LIMITATIONS:\s*(.*?)(?=\n(?:CONFIDENCE|ANSWER_TYPE):|$)",
        }

        for key, pattern in section_patterns.items():
            match = re.search(pattern, response_text, re.DOTALL | re.IGNORECASE)
            if match:
                sections[key] = match.group(1).strip()

        # Extract confidence score
        conf_match = re.search(r"CONFIDENCE:\s*([0-9.]+)", response_text, re.IGNORECASE)
        if conf_match:
            try:
                confidence = float(conf_match.group(1))
                confidence = max(0.0, min(1.0, confidence))
            except ValueError:
                confidence = 0.7

        # Extract answer type
        type_match = re.search(r"ANSWER_TYPE:\s*(\w+)", response_text, re.IGNORECASE)
        if type_match:
            answer_type = type_match.group(1).lower()
            valid_types = {"factual", "analytical", "comparative", "explanatory", "speculative"}
            if answer_type not in valid_types:
                answer_type = "factual"

        # Build the primary answer text from direct answer + supporting evidence
        answer_text = sections.get("direct_answer", "")
        if not answer_text:
            # Fallback: use whole response up to first section marker
            first_section = re.search(r"\n[A-Z_]+:", response_text)
            answer_text = response_text[:first_section.start()].strip() if first_section else response_text.strip()

        # Extract citations from source_citations section
        citations = self._extract_citations(sections.get("source_citations", ""), synthesized)

        return GeneratedAnswer(
            answer_text=answer_text,
            citations=citations,
            confidence=confidence,
            answer_type=answer_type,
            sections=sections,
        )

    def _extract_citations(self, citations_text: str, synthesized: str) -> List[Dict[str, Any]]:
        """Extract citations as list of dicts with paper, claim, page_estimate fields."""
        citations = []

        if not citations_text:
            # Try to extract paper references from synthesized evidence
            paper_refs = re.findall(r"\[([^\]]+)\]|\b([A-Z][a-z]+(?:\s+et\s+al\.)?(?:\s+\d{4})?)\b", synthesized)
            for ref in paper_refs[:5]:
                paper_name = ref[0] or ref[1]
                if paper_name and len(paper_name) > 3:
                    citations.append({
                        "paper": paper_name,
                        "claim": "Referenced in synthesized evidence",
                        "page_estimate": None,
                    })
            return citations

        # Parse each line of citations_text
        for line in citations_text.strip().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            # Remove leading bullet/dash
            line = re.sub(r"^[-*•]\s*", "", line)

            # Format: [Paper Name]: claim text  OR  Paper Name: claim text
            bracket_match = re.match(r"\[([^\]]+)\]:\s*(.*)", line)
            colon_match = re.match(r"([^:]+):\s+(.*)", line) if not bracket_match else None

            if bracket_match:
                paper = bracket_match.group(1).strip()
                claim = bracket_match.group(2).strip()
            elif colon_match:
                paper = colon_match.group(1).strip()
                claim = colon_match.group(2).strip()
            else:
                paper = line
                claim = ""

            if not paper:
                continue

            # Attempt to extract a page number hint from the claim
            page_estimate = None
            page_match = re.search(r"\bp(?:age|p?)\.?\s*(\d+)", claim, re.IGNORECASE)
            if page_match:
                try:
                    page_estimate = int(page_match.group(1))
                except ValueError:
                    pass

            citations.append({
                "paper": paper,
                "claim": claim,
                "page_estimate": page_estimate,
            })

        return citations

    def _fallback_answer(
        self, query: str, synthesized: str, key_findings: list
    ) -> GeneratedAnswer:
        """Construct a basic answer from reasoning_result when the API call fails."""
        logger.warning("Using fallback answer construction (no Claude API response).")

        answer_text = synthesized[:500] if synthesized else f"Unable to generate a full answer for: {query}"

        sections = {
            "direct_answer": answer_text,
            "supporting_evidence": synthesized,
            "source_citations": "",
            "limitations": "Answer generated from raw evidence without AI synthesis due to API error.",
        }

        citations: List[Dict[str, Any]] = []
        for finding in key_findings[:5]:
            citations.append({
                "paper": str(finding),
                "claim": "Key finding from evidence",
                "page_estimate": None,
            })

        return GeneratedAnswer(
            answer_text=answer_text,
            citations=citations,
            confidence=0.3,
            answer_type="factual",
            sections=sections,
        )
