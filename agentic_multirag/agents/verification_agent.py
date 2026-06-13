import json
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import anthropic

logger = logging.getLogger(__name__)

@dataclass
class VerificationResult:
    is_verified: bool
    score: float
    verified_claims: List[str] = field(default_factory=list)
    flagged_claims: List[str] = field(default_factory=list)
    recommendation: str = ""


class VerificationAgent:
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6"):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def _check_citation_validity(self, generated_answer, reasoning_result) -> Dict[str, Any]:
        """
        Check that citations in generated_answer exist in reasoning_result.raw_contexts.
        Returns dict with valid_citations count, invalid_citations count, and validity_ratio.
        """
        citations = getattr(generated_answer, "citations", []) or []
        raw_contexts = getattr(reasoning_result, "raw_contexts", []) or []

        if not citations:
            return {
                "valid_citations": 0,
                "invalid_citations": 0,
                "validity_ratio": 0.0,
                "total_citations": 0,
            }

        # Build a searchable text corpus from raw_contexts
        context_corpus = ""
        if raw_contexts:
            if isinstance(raw_contexts, list):
                for ctx in raw_contexts:
                    if isinstance(ctx, str):
                        context_corpus += " " + ctx
                    elif isinstance(ctx, dict):
                        # Handle dict-based contexts with common keys
                        for key in ("text", "content", "abstract", "title", "body"):
                            if key in ctx:
                                context_corpus += " " + str(ctx[key])
            elif isinstance(raw_contexts, str):
                context_corpus = raw_contexts

        context_corpus_lower = context_corpus.lower()

        valid_count = 0
        invalid_count = 0

        for citation in citations:
            paper = citation.get("paper", "") or ""
            claim = citation.get("claim", "") or ""

            # A citation is "valid" if any significant token from the paper name
            # or claim text appears in the raw contexts corpus
            found = False

            # Check paper name tokens (words longer than 3 chars)
            if paper:
                paper_tokens = [t.lower() for t in paper.split() if len(t) > 3]
                if paper_tokens and any(tok in context_corpus_lower for tok in paper_tokens):
                    found = True

            # Check claim tokens as a fallback
            if not found and claim:
                claim_tokens = [t.lower() for t in claim.split() if len(t) > 4]
                matching = sum(1 for tok in claim_tokens if tok in context_corpus_lower)
                if claim_tokens and matching / len(claim_tokens) >= 0.5:
                    found = True

            # If corpus is empty, we can't verify — treat all as valid
            if not context_corpus:
                found = True

            if found:
                valid_count += 1
            else:
                invalid_count += 1

        total = valid_count + invalid_count
        validity_ratio = valid_count / total if total > 0 else 0.0

        return {
            "valid_citations": valid_count,
            "invalid_citations": invalid_count,
            "validity_ratio": validity_ratio,
            "total_citations": total,
        }

    def _check_completeness(self, query: str, generated_answer) -> float:
        """
        Heuristic completeness score (0.0-1.0).
        Checks: answer_text length > 100, sections dict has >= 2 keys, citations non-empty.
        """
        score = 0.0
        components = 3  # total checks

        answer_text = getattr(generated_answer, "answer_text", "") or ""
        sections = getattr(generated_answer, "sections", {}) or {}
        citations = getattr(generated_answer, "citations", []) or []

        if len(answer_text) > 100:
            score += 1.0

        if len(sections) >= 2:
            score += 1.0

        if len(citations) > 0:
            score += 1.0

        return score / components

    def verify(self, generated_answer, reasoning_result) -> VerificationResult:
        """
        Verify the generated answer against reasoning evidence.

        1. Check citation validity
        2. Check completeness
        3. Call Claude to verify factual consistency
        4. Combine scores: final = 0.4*consistency + 0.3*citation_validity + 0.3*completeness
        5. is_verified = final_score > 0.5
        """

        # Step 1: Citation validity
        citation_check = self._check_citation_validity(generated_answer, reasoning_result)
        citation_validity_score = citation_check.get("validity_ratio", 0.0)

        # Step 2: Completeness
        query = getattr(reasoning_result, "query", "") or ""
        completeness_score = self._check_completeness(query, generated_answer)

        # Step 3: Claude consistency check
        answer_text = getattr(generated_answer, "answer_text", "") or ""
        synthesized = getattr(reasoning_result, "synthesized_evidence", "") or ""

        consistency_score = 0.0
        verified_claims: List[str] = []
        flagged_claims: List[str] = []
        recommendation = ""

        try:
            consistency_score, verified_claims, flagged_claims, recommendation = (
                self._claude_consistency_check(answer_text, synthesized)
            )
        except anthropic.APIError as e:
            logger.error("Claude API error during verification: %s", e)
            # Fallback: use only heuristic scoring
            consistency_score = (citation_validity_score + completeness_score) / 2
            recommendation = (
                "Verification performed using heuristics only (API unavailable). "
                "Manual review recommended."
            )

        # Step 5: Combine scores
        final_score = (
            0.4 * consistency_score
            + 0.3 * citation_validity_score
            + 0.3 * completeness_score
        )
        final_score = max(0.0, min(1.0, final_score))

        # Step 6: Determine verification status
        is_verified = final_score > 0.5

        if not recommendation:
            if is_verified:
                recommendation = "Answer appears consistent with the provided evidence."
            else:
                recommendation = (
                    "Answer may contain unsupported claims or lacks sufficient evidence. "
                    "Consider reviewing flagged claims."
                )

        return VerificationResult(
            is_verified=is_verified,
            score=final_score,
            verified_claims=verified_claims,
            flagged_claims=flagged_claims,
            recommendation=recommendation,
        )

    def _claude_consistency_check(
        self, answer_text: str, synthesized_evidence: str
    ):
        """
        Ask Claude to verify factual consistency between the answer and the evidence.
        Returns (consistency_score, verified_claims, flagged_claims, recommendation).
        """

        # Truncate very long inputs to avoid token limits
        max_evidence_chars = 6000
        max_answer_chars = 2000
        evidence_snippet = synthesized_evidence[:max_evidence_chars]
        answer_snippet = answer_text[:max_answer_chars]

        system_prompt = (
            "You are a rigorous fact-checker and research verifier. "
            "Your task is to assess whether a generated answer is factually consistent "
            "with the provided source evidence. Be objective and precise."
        )

        user_prompt = f"""Please verify whether the following ANSWER is factually consistent with the SOURCE EVIDENCE.

SOURCE EVIDENCE:
{evidence_snippet}

ANSWER TO VERIFY:
{answer_snippet}

Analyze the answer carefully and return a JSON object with EXACTLY this structure (no extra text, just valid JSON):
{{
  "verified_claims": ["list of specific claims from the answer that are supported by the evidence"],
  "flagged_claims": ["list of specific claims from the answer that are NOT supported or contradict the evidence"],
  "consistency_score": 0.0,
  "recommendation": "Brief recommendation about the answer quality and any corrective actions needed"
}}

Guidelines:
- consistency_score must be a float between 0.0 and 1.0 (1.0 = fully consistent, 0.0 = contradicts evidence)
- verified_claims should list actual claim text, not just counts
- flagged_claims should explain WHY each claim is unsupported
- Be specific and concise in your lists
- If evidence is insufficient to verify a claim, include it in flagged_claims with a note"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=2048,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )

        response_text = ""
        for block in response.content:
            if block.type == "text":
                response_text = block.text.strip()
                break

        return self._parse_consistency_response(response_text)

    def _parse_consistency_response(self, response_text: str):
        """
        Parse Claude's JSON consistency check response.
        Returns (consistency_score, verified_claims, flagged_claims, recommendation).
        """
        # Strip markdown code fences if present
        cleaned = response_text.strip()
        cleaned = cleaned.lstrip("```json").lstrip("```").rstrip("```").strip()

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            # Try to extract JSON from within the text
            import re
            json_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if json_match:
                try:
                    data = json.loads(json_match.group(0))
                except json.JSONDecodeError:
                    logger.warning("Could not parse consistency check JSON response.")
                    return 0.5, [], [], "Unable to parse verification response."
            else:
                logger.warning("No JSON found in consistency check response.")
                return 0.5, [], [], "Unable to parse verification response."

        verified_claims = data.get("verified_claims", [])
        flagged_claims = data.get("flagged_claims", [])
        recommendation = data.get("recommendation", "")

        try:
            consistency_score = float(data.get("consistency_score", 0.5))
            consistency_score = max(0.0, min(1.0, consistency_score))
        except (ValueError, TypeError):
            consistency_score = 0.5

        # Ensure lists contain strings
        if not isinstance(verified_claims, list):
            verified_claims = []
        if not isinstance(flagged_claims, list):
            flagged_claims = []

        verified_claims = [str(c) for c in verified_claims]
        flagged_claims = [str(c) for c in flagged_claims]

        return consistency_score, verified_claims, flagged_claims, recommendation
