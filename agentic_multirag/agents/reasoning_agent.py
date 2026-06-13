"""Reasoning Agent - synthesizes evidence from all retrieval contexts using chain-of-thought reasoning."""

import json
import logging
import re
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

import anthropic

logger = logging.getLogger(__name__)


@dataclass
class ReasoningResult:
    query: str
    synthesized_evidence: str
    reasoning_chain: List[str] = field(default_factory=list)
    key_findings: List[str] = field(default_factory=list)
    confidence: float = 0.0
    source_attribution: Dict[str, List[str]] = field(default_factory=dict)
    raw_response: str = ""


SYSTEM_PROMPT = """You are an expert research analyst with deep knowledge in machine learning and AI.
Your task is to synthesize evidence from multiple retrieval sources and produce rigorous, 
chain-of-thought reasoning to answer research queries.

When given evidence from different sources (text chunks, tables, figures, graph relationships),
you must:
1. Identify the most relevant pieces of evidence
2. Cross-reference claims across sources
3. Build a step-by-step reasoning chain
4. Identify key findings
5. Note any contradictions or gaps

Return a JSON object with these fields:
- synthesized_evidence: A comprehensive synthesis of all evidence (2-4 paragraphs)
- reasoning_chain: Array of reasoning steps (each step as a string)
- key_findings: Array of the most important findings (5-10 bullet points)
- confidence: Float 0.0-1.0 representing confidence in the synthesis
- source_attribution: Dict mapping finding categories to list of source references

Return ONLY valid JSON, no markdown code blocks."""


class ReasoningAgent:
    def __init__(self, config):
        self.config = config
        self.client = anthropic.Anthropic(api_key=config.anthropic_api_key)
        self.model = config.llm_model

    def synthesize(
        self,
        query: str,
        multimodal_ctx=None,
        hierarchical_ctx=None,
        adaptive_ctx=None,
        graph_ctx=None,
    ) -> ReasoningResult:
        """Synthesize evidence from all retrieval contexts using Claude."""
        context_str = self._build_context_string(
            multimodal_ctx, hierarchical_ctx, adaptive_ctx, graph_ctx
        )

        user_message = f"""Query: {query}

Retrieved Evidence:
{context_str}

Synthesize the above evidence and provide chain-of-thought reasoning to answer the query."""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=3000,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message}],
            )
            raw_text = ""
            for block in response.content:
                if hasattr(block, "text"):
                    raw_text = block.text
                    break
            return self._parse_reasoning_response(raw_text, query)
        except Exception as exc:
            logger.error("ReasoningAgent Claude call failed: %s", exc)
            return self._fallback_reasoning(query, context_str)

    # ------------------------------------------------------------------
    # Context building
    # ------------------------------------------------------------------

    def _build_context_string(
        self, multimodal_ctx, hierarchical_ctx, adaptive_ctx, graph_ctx
    ) -> str:
        parts = []

        if multimodal_ctx is not None:
            parts.append("=== MULTIMODAL CONTEXT ===")
            texts = getattr(multimodal_ctx, "texts", []) or []
            for i, item in enumerate(texts[:3]):
                content = item.get("content", "") if isinstance(item, dict) else str(item)
                source = item.get("source", "unknown") if isinstance(item, dict) else "unknown"
                parts.append(f"[Text {i+1} from {source}]: {content[:400]}")

            images = getattr(multimodal_ctx, "images", []) or []
            for i, item in enumerate(images[:2]):
                content = item.get("content", "") if isinstance(item, dict) else str(item)
                parts.append(f"[Figure {i+1}]: {content[:300]}")

            tables = getattr(multimodal_ctx, "tables", []) or []
            for i, item in enumerate(tables[:2]):
                content = item.get("content", "") if isinstance(item, dict) else str(item)
                parts.append(f"[Table {i+1}]: {content[:300]}")

        if hierarchical_ctx is not None:
            parts.append("\n=== HIERARCHICAL CONTEXT ===")
            doc_level = getattr(hierarchical_ctx, "document_level", []) or []
            for i, item in enumerate(doc_level[:2]):
                content = item.get("content", "") if isinstance(item, dict) else str(item)
                parts.append(f"[Document Level {i+1}]: {content[:500]}")

            chunk_level = getattr(hierarchical_ctx, "chunk_level", []) or []
            for i, item in enumerate(chunk_level[:3]):
                content = item.get("content", "") if isinstance(item, dict) else str(item)
                parts.append(f"[Chunk Level {i+1}]: {content[:300]}")

        if adaptive_ctx is not None:
            parts.append("\n=== ADAPTIVE CONTEXT ===")
            strategy = getattr(adaptive_ctx, "strategy_used", "unknown")
            parts.append(f"Strategy used: {strategy}")
            results = getattr(adaptive_ctx, "results", []) or []
            for i, item in enumerate(results[:3]):
                content = item.get("content", "") if isinstance(item, dict) else str(item)
                score = item.get("score", 0.0) if isinstance(item, dict) else 0.0
                parts.append(f"[Adaptive Result {i+1} (score={score:.3f})]: {content[:400]}")

        if graph_ctx is not None:
            parts.append("\n=== GRAPH CONTEXT ===")
            entities = getattr(graph_ctx, "entities", []) or []
            if entities:
                parts.append(f"Entities: {', '.join(str(e) for e in entities[:15])}")

            facts = getattr(graph_ctx, "facts", []) or []
            if facts:
                parts.append("Knowledge graph facts:")
                for fact in facts[:10]:
                    parts.append(f"  - {fact}")

            relationships = getattr(graph_ctx, "relationships", []) or []
            if relationships:
                for rel in relationships[:5]:
                    src = rel.get("source", "")
                    relation = rel.get("relation", "")
                    tgt = rel.get("target", "")
                    parts.append(f"  Graph edge: {src} --[{relation}]--> {tgt}")

        return "\n".join(parts) if parts else "No context available."

    # ------------------------------------------------------------------
    # Response parsing
    # ------------------------------------------------------------------

    def _parse_reasoning_response(self, raw_text: str, query: str) -> ReasoningResult:
        """Parse Claude's JSON reasoning response."""
        try:
            # Strip markdown code fences if present
            cleaned = re.sub(r"```(?:json)?\s*", "", raw_text).strip().rstrip("```").strip()
            data = json.loads(cleaned)
        except (json.JSONDecodeError, ValueError):
            # Try to extract JSON block
            json_match = re.search(r"\{[\s\S]+\}", raw_text)
            if json_match:
                try:
                    data = json.loads(json_match.group(0))
                except (json.JSONDecodeError, ValueError):
                    return self._fallback_reasoning(query, raw_text)
            else:
                return self._fallback_reasoning(query, raw_text)

        return ReasoningResult(
            query=query,
            synthesized_evidence=data.get("synthesized_evidence", raw_text[:1000]),
            reasoning_chain=data.get("reasoning_chain", []),
            key_findings=data.get("key_findings", []),
            confidence=float(data.get("confidence", 0.6)),
            source_attribution=data.get("source_attribution", {}),
            raw_response=raw_text,
        )

    def _fallback_reasoning(self, query: str, context: str) -> ReasoningResult:
        """Construct a basic ReasoningResult when Claude is unavailable."""
        logger.warning("Using fallback reasoning for query: %s", query[:60])
        sentences = [s.strip() for s in context.split(". ") if len(s.strip()) > 20]
        key_findings = sentences[:5]
        reasoning_chain = [
            f"Step 1: Identified query: {query[:100]}",
            "Step 2: Retrieved evidence from multiple sources.",
            "Step 3: Synthesized available text content.",
            "Step 4: Generated findings from retrieved passages.",
        ]
        return ReasoningResult(
            query=query,
            synthesized_evidence=context[:800] if context else "No evidence available.",
            reasoning_chain=reasoning_chain,
            key_findings=key_findings,
            confidence=0.3,
            source_attribution={"general": ["retrieved context"]},
            raw_response="",
        )
