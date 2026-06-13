"""Query Understanding Agent - analyzes user queries to determine complexity, type, and retrieval strategy."""

import json
import logging
import re
from dataclasses import dataclass, field
from typing import List
import anthropic

logger = logging.getLogger(__name__)


@dataclass
class QueryAnalysis:
    query: str
    complexity: str  # "simple", "medium", "complex"
    query_type: str  # "factual", "relational", "comparative", "multimodal", "analytical"
    entities: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    recommended_strategies: List[str] = field(default_factory=list)
    modalities_needed: List[str] = field(default_factory=list)
    reasoning: str = ""


SYSTEM_PROMPT = """You are a query analysis expert for a research paper RAG system.
Analyze the user query and return a JSON object with these fields:
- complexity: "simple" (single fact), "medium" (requires synthesis), or "complex" (multi-step reasoning)
- query_type: "factual" (specific fact), "relational" (relationships between entities),
  "comparative" (compare things), "multimodal" (needs images/tables), or "analytical" (deep analysis)
- entities: list of key named entities (paper titles, authors, models, datasets, methods)
- keywords: list of important keywords for retrieval
- recommended_strategies: list from ["vector_search", "keyword_search", "hybrid_search",
  "graph_retrieval", "hierarchical"]
- modalities_needed: list from ["text", "image", "table"]
- reasoning: brief explanation of your analysis

Return ONLY valid JSON, no markdown.
"""


class QueryUnderstandingAgent:
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6"):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def analyze(self, query: str) -> QueryAnalysis:
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=512,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": f"Analyze this query: {query}"}],
            )
            raw = response.content[0].text.strip()

            # Strip markdown code fences if the model added them
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
                raw = raw.strip()

            data = json.loads(raw)

        except Exception as exc:
            logger.warning("QueryUnderstandingAgent.analyze failed (%s). Using defaults.", exc)
            data = self._fallback_analysis(query)

        return QueryAnalysis(
            query=query,
            complexity=data.get("complexity", "medium"),
            query_type=data.get("query_type", "factual"),
            entities=data.get("entities", []),
            keywords=data.get("keywords", query.split()),
            recommended_strategies=data.get("recommended_strategies", ["vector_search"]),
            modalities_needed=data.get("modalities_needed", ["text"]),
            reasoning=data.get("reasoning", ""),
        )

    # ------------------------------------------------------------------
    # Fallback heuristic (used when the API call or JSON parsing fails)
    # ------------------------------------------------------------------

    def _fallback_analysis(self, query: str) -> dict:
        words = re.findall(r"\b\w+\b", query.lower())

        comparative_kw = {"compare", "difference", "versus", "vs", "better", "contrast"}
        relational_kw = {"cite", "reference", "related", "build", "uses", "based"}
        visual_kw = {"figure", "diagram", "image", "table", "chart", "architecture"}

        if any(w in comparative_kw for w in words):
            query_type, strategies, complexity = (
                "comparative", ["hybrid_search", "graph_retrieval"], "complex"
            )
        elif any(w in relational_kw for w in words):
            query_type, strategies, complexity = (
                "relational", ["graph_retrieval", "vector_search"], "medium"
            )
        elif any(w in visual_kw for w in words):
            return {
                "complexity": "medium",
                "query_type": "multimodal",
                "entities": [],
                "keywords": words[:8],
                "recommended_strategies": ["vector_search"],
                "modalities_needed": ["text", "image", "table"],
                "reasoning": "Fallback: detected visual content keywords",
            }
        elif len(words) > 12:
            query_type, strategies, complexity = (
                "analytical", ["hybrid_search", "hierarchical", "graph_retrieval"], "complex"
            )
        else:
            query_type, strategies, complexity = (
                "factual", ["vector_search"], "simple"
            )

        modalities = ["text"]
        if any(w in visual_kw for w in words):
            modalities = ["text", "image", "table"]

        return {
            "complexity": complexity,
            "query_type": query_type,
            "entities": [],
            "keywords": words[:8],
            "recommended_strategies": strategies,
            "modalities_needed": modalities,
            "reasoning": "Fallback heuristic analysis",
        }
