import logging
import time
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import sys
import os

# Add parent to path if needed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from .config import config
    from .agents.query_understanding_agent import QueryUnderstandingAgent, QueryAnalysis
    from .agents.multimodal_retrieval_agent import MultimodalRetrievalAgent, MultimodalContext
    from .agents.hierarchical_retrieval_agent import HierarchicalRetrievalAgent, HierarchicalContext
    from .agents.adaptive_strategy_agent import AdaptiveStrategyAgent, AdaptiveContext
except ImportError:
    from config import config
    from agents.query_understanding_agent import QueryUnderstandingAgent, QueryAnalysis
    from agents.multimodal_retrieval_agent import MultimodalRetrievalAgent, MultimodalContext
    from agents.hierarchical_retrieval_agent import HierarchicalRetrievalAgent, HierarchicalContext
    from agents.adaptive_strategy_agent import AdaptiveStrategyAgent, AdaptiveContext

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Stub classes for agents not yet implemented as separate modules
# ---------------------------------------------------------------------------

from dataclasses import dataclass as _dc, field as _field
from typing import List as _List, Dict as _Dict, Any as _Any, Optional as _Optional


@_dc
class GraphContext:
    query: str
    nodes: _List[_Dict[str, _Any]] = _field(default_factory=list)
    edges: _List[_Dict[str, _Any]] = _field(default_factory=list)
    subgraph_summary: str = ""


class GraphRetrievalAgent:
    """Knowledge-graph retrieval agent.  Builds a simple entity-co-occurrence
    graph from ingested documents and retrieves related nodes at query time."""

    def __init__(self, graph_file_path: str = "knowledge_graph.pkl"):
        self.graph_file_path = graph_file_path
        self._graph: _Dict[str, _Any] = {}   # entity -> {neighbours: [...]}
        self._doc_store: _List[_Dict[str, _Any]] = []

    # ------------------------------------------------------------------
    def build_graph(self, documents: list) -> None:
        import re
        self._doc_store = documents
        graph: _Dict[str, set] = {}

        for doc in documents:
            paper_id = doc.get("id", doc.get("paper_id", "unknown"))
            # Collect candidate entities: title words + section headings
            entities: _List[str] = []
            title_words = [w for w in re.findall(r"\b[A-Z][a-z]+\b", doc.get("title", ""))]
            entities.extend(title_words)
            for key in doc.get("sections", {}).keys():
                entities.append(key)

            # Deduplicate and build co-occurrence edges
            entities = list(set(entities))
            for i, e1 in enumerate(entities):
                if e1 not in graph:
                    graph[e1] = set()
                for e2 in entities[i + 1:]:
                    graph[e1].add(e2)
                    if e2 not in graph:
                        graph[e2] = set()
                    graph[e2].add(e1)

        # Serialise as plain dict for easy lookup
        self._graph = {k: list(v) for k, v in graph.items()}
        logger.info("GraphRetrievalAgent: built graph with %d nodes", len(self._graph))

    # ------------------------------------------------------------------
    def retrieve(self, query: str, entities: _List[str] = None, top_k: int = 5) -> GraphContext:
        import re
        ctx = GraphContext(query=query)
        if not self._graph:
            return ctx

        # Find query entities by matching graph nodes to query words
        query_words = set(re.findall(r"\b\w+\b", query.lower()))
        seed_nodes: _List[str] = []
        for node in self._graph:
            if node.lower() in query_words:
                seed_nodes.append(node)

        # Also include any explicitly provided entities
        for ent in (entities or []):
            for node in self._graph:
                if ent.lower() in node.lower() and node not in seed_nodes:
                    seed_nodes.append(node)

        # BFS up to 2 hops
        visited: set = set()
        frontier = list(seed_nodes)[:top_k]
        hop = 0
        while frontier and hop < config.max_graph_hops:
            next_frontier = []
            for node in frontier:
                if node in visited:
                    continue
                visited.add(node)
                ctx.nodes.append({"entity": node, "hop": hop})
                neighbours = self._graph.get(node, [])
                for nb in neighbours[:3]:
                    ctx.edges.append({"from": node, "to": nb})
                    if nb not in visited:
                        next_frontier.append(nb)
            frontier = next_frontier
            hop += 1

        ctx.subgraph_summary = (
            f"Found {len(ctx.nodes)} entity nodes and {len(ctx.edges)} edges "
            f"starting from seeds: {seed_nodes[:5]}"
        )
        return ctx


@_dc
class ReasoningResult:
    query: str
    reasoning_steps: _List[str] = _field(default_factory=list)
    key_insights: _List[str] = _field(default_factory=list)
    confidence: float = 0.0
    reasoning_summary: str = ""


class ReasoningAgent:
    """Chain-of-thought reasoning agent that synthesises evidence from all
    retrieval contexts before answer generation."""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6"):
        import anthropic
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    # ------------------------------------------------------------------
    def reason(
        self,
        query: str,
        multimodal_ctx: _Optional[MultimodalContext] = None,
        hierarchical_ctx: _Optional[HierarchicalContext] = None,
        adaptive_ctx: _Optional[AdaptiveContext] = None,
        graph_ctx: _Optional[GraphContext] = None,
    ) -> ReasoningResult:
        # Compile evidence snippets
        snippets: _List[str] = []
        if multimodal_ctx:
            for item in (multimodal_ctx.texts + multimodal_ctx.tables + multimodal_ctx.images)[:6]:
                snippets.append(f"[multimodal] {item.get('content', '')[:300]}")
        if hierarchical_ctx:
            chunk_level = getattr(hierarchical_ctx, 'chunk_results', getattr(hierarchical_ctx, 'chunk_level', []))
            section_level = getattr(hierarchical_ctx, 'section_results', getattr(hierarchical_ctx, 'section_level', []))
            for item in (chunk_level or section_level)[:4]:
                snippets.append(f"[hierarchical] {item.get('content', '')[:300]}")
        if adaptive_ctx:
            for item in adaptive_ctx.results[:4]:
                snippets.append(f"[adaptive/{adaptive_ctx.strategy_used}] {item.get('content', '')[:300]}")
        if graph_ctx:
            facts = getattr(graph_ctx, 'facts', [])
            summary = getattr(graph_ctx, 'subgraph_summary', '; '.join(facts[:3]) if facts else '')
            snippets.append(f"[graph] {summary}")

        evidence_block = "\n\n".join(snippets) or "No evidence retrieved."

        prompt = (
            f"You are a rigorous research assistant performing chain-of-thought reasoning.\n\n"
            f"QUERY: {query}\n\n"
            f"EVIDENCE:\n{evidence_block}\n\n"
            f"Perform step-by-step reasoning. Return a JSON object with:\n"
            f"- reasoning_steps: list of reasoning step strings\n"
            f"- key_insights: list of the most important findings\n"
            f"- confidence: float 0-1 indicating your confidence\n"
            f"- reasoning_summary: one-paragraph summary\n"
            f"Return ONLY valid JSON."
        )

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}],
            )
            import json, re
            raw = response.content[0].text.strip()
            if raw.startswith("```"):
                raw = re.sub(r"^```[a-z]*\n?", "", raw)
                raw = re.sub(r"\n?```$", "", raw)
            data = json.loads(raw)
        except Exception as exc:
            logger.warning("ReasoningAgent failed (%s). Using fallback.", exc)
            data = {
                "reasoning_steps": [f"Retrieved {len(snippets)} evidence snippets for the query."],
                "key_insights": [],
                "confidence": 0.5,
                "reasoning_summary": f"Analysis of query: {query}",
            }

        return ReasoningResult(
            query=query,
            reasoning_steps=data.get("reasoning_steps", []),
            key_insights=data.get("key_insights", []),
            confidence=float(data.get("confidence", 0.5)),
            reasoning_summary=data.get("reasoning_summary", ""),
        )


@_dc
class GeneratedAnswer:
    query: str
    answer: str = ""
    citations: _List[str] = _field(default_factory=list)
    confidence: float = 0.0


class AnswerGenerationAgent:
    """Generates a final grounded answer with citations."""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6"):
        import anthropic
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    # ------------------------------------------------------------------
    def generate(
        self,
        query: str,
        reasoning_result: _Optional[ReasoningResult] = None,
        multimodal_ctx: _Optional[MultimodalContext] = None,
        hierarchical_ctx: _Optional[HierarchicalContext] = None,
        adaptive_ctx: _Optional[AdaptiveContext] = None,
        graph_ctx: _Optional[GraphContext] = None,
    ) -> GeneratedAnswer:
        # Build context block
        context_parts: _List[str] = []
        if reasoning_result:
            context_parts.append("REASONING SUMMARY:\n" + reasoning_result.reasoning_summary)
            if reasoning_result.key_insights:
                context_parts.append("KEY INSIGHTS:\n" + "\n".join(f"- {i}" for i in reasoning_result.key_insights))

        sources: _List[str] = []
        if multimodal_ctx:
            for item in multimodal_ctx.texts[:3]:
                context_parts.append(f"TEXT: {item.get('content', '')[:400]}")
                src = item.get("source", "")
                if src and src not in sources:
                    sources.append(src)
        if adaptive_ctx:
            for item in adaptive_ctx.results[:3]:
                context_parts.append(f"RETRIEVED: {item.get('content', '')[:400]}")
                src = item.get("metadata", {}).get("paper_id", "") or item.get("metadata", {}).get("title", "")
                if src and src not in sources:
                    sources.append(src)

        context_block = "\n\n".join(context_parts) or "No context available."

        prompt = (
            f"You are a helpful research assistant. Answer the query below using the provided context.\n\n"
            f"QUERY: {query}\n\n"
            f"CONTEXT:\n{context_block}\n\n"
            f"Provide a comprehensive, well-structured answer. "
            f"Cite sources as [source_id] where applicable. "
            f"End with a 'Confidence:' line (0.0 - 1.0)."
        )

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}],
            )
            answer_text = response.content[0].text.strip()

            # Extract confidence if present
            import re
            conf_match = re.search(r"[Cc]onfidence[:\s]+([0-9.]+)", answer_text)
            confidence = float(conf_match.group(1)) if conf_match else 0.7
            confidence = min(1.0, max(0.0, confidence))
        except Exception as exc:
            logger.warning("AnswerGenerationAgent failed (%s). Using fallback.", exc)
            answer_text = f"Based on the available evidence, the answer to '{query}' could not be fully determined."
            confidence = 0.3

        return GeneratedAnswer(
            query=query,
            answer=answer_text,
            citations=sources,
            confidence=confidence,
        )


@_dc
class VerificationResult:
    query: str
    answer: str
    is_grounded: bool = True
    issues: _List[str] = _field(default_factory=list)
    revised_answer: str = ""
    verification_score: float = 0.0


class VerificationAgent:
    """Verifies that the generated answer is grounded in the retrieved evidence."""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6"):
        import anthropic
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    # ------------------------------------------------------------------
    def verify(
        self,
        query: str,
        answer: GeneratedAnswer,
        multimodal_ctx: _Optional[MultimodalContext] = None,
        adaptive_ctx: _Optional[AdaptiveContext] = None,
    ) -> VerificationResult:
        # Gather a small evidence sample to check against
        evidence_snippets: _List[str] = []
        if multimodal_ctx:
            for item in multimodal_ctx.texts[:3]:
                evidence_snippets.append(item.get("content", "")[:200])
        if adaptive_ctx:
            for item in adaptive_ctx.results[:3]:
                evidence_snippets.append(item.get("content", "")[:200])

        evidence_block = "\n".join(evidence_snippets) or "No evidence available."

        prompt = (
            f"You are a fact-checking agent. Verify whether the ANSWER is grounded in the EVIDENCE.\n\n"
            f"QUERY: {query}\n\n"
            f"ANSWER:\n{answer.answer[:800]}\n\n"
            f"EVIDENCE:\n{evidence_block}\n\n"
            f"Return a JSON object with:\n"
            f"- is_grounded: bool\n"
            f"- issues: list of strings describing any unsupported claims\n"
            f"- revised_answer: corrected answer if needed, else empty string\n"
            f"- verification_score: float 0-1\n"
            f"Return ONLY valid JSON."
        )

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=768,
                messages=[{"role": "user", "content": prompt}],
            )
            import json, re
            raw = response.content[0].text.strip()
            if raw.startswith("```"):
                raw = re.sub(r"^```[a-z]*\n?", "", raw)
                raw = re.sub(r"\n?```$", "", raw)
            data = json.loads(raw)
        except Exception as exc:
            logger.warning("VerificationAgent failed (%s). Using fallback.", exc)
            data = {
                "is_grounded": True,
                "issues": [],
                "revised_answer": "",
                "verification_score": answer.confidence,
            }

        return VerificationResult(
            query=query,
            answer=answer.answer,
            is_grounded=bool(data.get("is_grounded", True)),
            issues=data.get("issues", []),
            revised_answer=data.get("revised_answer", ""),
            verification_score=float(data.get("verification_score", answer.confidence)),
        )


# ---------------------------------------------------------------------------
# Pipeline response dataclass
# ---------------------------------------------------------------------------

@dataclass
class PipelineResponse:
    query: str
    query_analysis: Optional[QueryAnalysis] = None
    multimodal_context: Optional[MultimodalContext] = None
    hierarchical_context: Optional[HierarchicalContext] = None
    adaptive_context: Optional[AdaptiveContext] = None
    graph_context: Optional[GraphContext] = None
    reasoning_result: Optional[ReasoningResult] = None
    generated_answer: Optional[GeneratedAnswer] = None
    verification_result: Optional[VerificationResult] = None
    processing_time: float = 0.0


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

class AgenticMultiRAGPipeline:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or config.anthropic_api_key
        logger.info("Initializing AgenticMultiRAGPipeline...")

        self.query_agent = QueryUnderstandingAgent(api_key=self.api_key, model=config.llm_model)
        self.multimodal_agent = MultimodalRetrievalAgent(collection_prefix="multirag_mm_v1")
        self.hierarchical_agent = HierarchicalRetrievalAgent()
        self.adaptive_agent = AdaptiveStrategyAgent()
        self.graph_agent = GraphRetrievalAgent(
            graph_file_path=getattr(config, "graph_save_path", "knowledge_graph.pkl")
        )
        self.reasoning_agent = ReasoningAgent(api_key=self.api_key, model=config.llm_model)
        self.answer_agent = AnswerGenerationAgent(api_key=self.api_key, model=config.llm_model)
        self.verification_agent = VerificationAgent(api_key=self.api_key, model=config.llm_model)

        self.indexed = False
        logger.info("Pipeline initialized successfully")

    # ------------------------------------------------------------------
    @staticmethod
    def _normalize_doc(doc: dict) -> dict:
        """Normalize document format: convert list-of-dicts sections to dict-of-str."""
        sections = doc.get("sections", {})
        if isinstance(sections, list):
            doc = dict(doc)  # shallow copy
            doc["sections"] = {
                s.get("section_name", s.get("title", f"section_{i}")): s.get("content", s.get("text", ""))
                for i, s in enumerate(sections)
            }
        if "paper_id" not in doc and "id" not in doc:
            import hashlib
            doc = dict(doc)
            doc["id"] = "paper_" + hashlib.md5(doc.get("title", "").encode()).hexdigest()[:8]
        return doc

    def ingest_documents(self, docs: list) -> None:
        """Index all provided documents into every retrieval agent."""
        docs = [self._normalize_doc(d) for d in docs]
        logger.info("Starting document ingestion for %d documents...", len(docs))
        total_start = time.time()

        # 1. Multimodal agent (text / table / figure collections)
        t0 = time.time()
        logger.info("  [1/4] Indexing documents into MultimodalRetrievalAgent...")
        self.multimodal_agent.index_documents(docs)
        logger.info("  [1/4] MultimodalRetrievalAgent done in %.2fs", time.time() - t0)

        # 2. Hierarchical agent (doc / section / paragraph / chunk levels)
        t0 = time.time()
        logger.info("  [2/4] Indexing documents into HierarchicalRetrievalAgent...")
        self.hierarchical_agent.index_documents(docs)
        logger.info("  [2/4] HierarchicalRetrievalAgent done in %.2fs", time.time() - t0)

        # 3. Adaptive strategy agent (vector + BM25 index)
        t0 = time.time()
        logger.info("  [3/4] Indexing documents into AdaptiveStrategyAgent...")
        self.adaptive_agent.index_documents(docs)
        logger.info("  [3/4] AdaptiveStrategyAgent done in %.2fs", time.time() - t0)

        # 4. Graph agent (entity co-occurrence graph)
        t0 = time.time()
        logger.info("  [4/4] Building knowledge graph with GraphRetrievalAgent...")
        self.graph_agent.build_graph(docs)
        logger.info("  [4/4] GraphRetrievalAgent done in %.2fs", time.time() - t0)

        self.indexed = True
        logger.info(
            "Document ingestion complete. Total time: %.2fs", time.time() - total_start
        )

    # ------------------------------------------------------------------
    def query(self, user_query: str) -> PipelineResponse:
        """Run the full agentic multi-RAG pipeline for a user query."""
        logger.info("=" * 60)
        logger.info("Processing query: %s", user_query)
        pipeline_start = time.time()

        response = PipelineResponse(query=user_query)

        # ----------------------------------------------------------
        # Step 1: Query understanding
        # ----------------------------------------------------------
        t0 = time.time()
        logger.info("[Step 1/7] Query understanding...")
        try:
            response.query_analysis = self.query_agent.analyze(user_query)
            logger.info(
                "[Step 1/7] Query analysis done in %.2fs — type=%s, complexity=%s, strategies=%s",
                time.time() - t0,
                response.query_analysis.query_type,
                response.query_analysis.complexity,
                response.query_analysis.recommended_strategies,
            )
        except Exception as exc:
            logger.warning("[Step 1/7] Query understanding failed: %s", exc)

        analysis = response.query_analysis
        entities = analysis.entities if analysis else []
        modalities = analysis.modalities_needed if analysis else ["text"]
        top_k = config.top_k

        # ----------------------------------------------------------
        # Step 2: Multimodal retrieval
        # ----------------------------------------------------------
        t0 = time.time()
        logger.info("[Step 2/7] Multimodal retrieval (modalities=%s)...", modalities)
        try:
            response.multimodal_context = self.multimodal_agent.retrieve(
                query=user_query,
                modalities=modalities,
                top_k=top_k,
            )
            mm_ctx = response.multimodal_context
            logger.info(
                "[Step 2/7] Multimodal retrieval done in %.2fs — texts=%d, images=%d, tables=%d",
                time.time() - t0,
                len(mm_ctx.texts),
                len(mm_ctx.images),
                len(mm_ctx.tables),
            )
        except Exception as exc:
            logger.warning("[Step 2/7] Multimodal retrieval failed: %s", exc)

        # ----------------------------------------------------------
        # Step 3: Hierarchical retrieval
        # ----------------------------------------------------------
        t0 = time.time()
        logger.info("[Step 3/7] Hierarchical retrieval...")
        try:
            response.hierarchical_context = self.hierarchical_agent.retrieve(
                query=user_query,
                top_k=top_k,
            )
            hier_ctx = response.hierarchical_context
            logger.info(
                "[Step 3/7] Hierarchical retrieval done in %.2fs — "
                "doc=%d, section=%d, para=%d, chunk=%d",
                time.time() - t0,
                len(getattr(hier_ctx, 'doc_results', getattr(hier_ctx, 'document_level', []))),
                len(getattr(hier_ctx, 'section_results', getattr(hier_ctx, 'section_level', []))),
                len(getattr(hier_ctx, 'para_results', getattr(hier_ctx, 'paragraph_level', []))),
                len(getattr(hier_ctx, 'chunk_results', getattr(hier_ctx, 'chunk_level', []))),
            )
        except Exception as exc:
            logger.warning("[Step 3/7] Hierarchical retrieval failed: %s", exc)

        # ----------------------------------------------------------
        # Step 4: Adaptive strategy retrieval
        # ----------------------------------------------------------
        t0 = time.time()
        logger.info("[Step 4/7] Adaptive strategy retrieval...")
        try:
            response.adaptive_context = self.adaptive_agent.retrieve(
                query=user_query,
                query_analysis=analysis,
                top_k=top_k,
            )
            adapt_ctx = response.adaptive_context
            logger.info(
                "[Step 4/7] Adaptive retrieval done in %.2fs — strategy=%s, results=%d",
                time.time() - t0,
                adapt_ctx.strategy_used,
                len(adapt_ctx.results),
            )
        except Exception as exc:
            logger.warning("[Step 4/7] Adaptive retrieval failed: %s", exc)

        # ----------------------------------------------------------
        # Step 5: Graph retrieval
        # ----------------------------------------------------------
        t0 = time.time()
        logger.info("[Step 5/7] Graph retrieval (entities=%s)...", entities)
        try:
            response.graph_context = self.graph_agent.retrieve(
                query=user_query,
                entities=entities,
            )
            graph_ctx = response.graph_context
            logger.info(
                "[Step 5/7] Graph retrieval done in %.2fs — nodes=%d, edges=%d",
                time.time() - t0,
                len(getattr(graph_ctx, 'entities', getattr(graph_ctx, 'nodes', []))),
                len(getattr(graph_ctx, 'relationships', getattr(graph_ctx, 'edges', []))),
            )
        except Exception as exc:
            logger.warning("[Step 5/7] Graph retrieval failed: %s", exc)

        # ----------------------------------------------------------
        # Step 6a: Reasoning over all retrieved contexts
        # ----------------------------------------------------------
        t0 = time.time()
        logger.info("[Step 6/7] Reasoning over retrieved contexts...")
        try:
            response.reasoning_result = self.reasoning_agent.reason(
                query=user_query,
                multimodal_ctx=response.multimodal_context,
                hierarchical_ctx=response.hierarchical_context,
                adaptive_ctx=response.adaptive_context,
                graph_ctx=response.graph_context,
            )
            logger.info(
                "[Step 6/7] Reasoning done in %.2fs — confidence=%.2f, steps=%d",
                time.time() - t0,
                response.reasoning_result.confidence,
                len(response.reasoning_result.reasoning_steps),
            )
        except Exception as exc:
            logger.warning("[Step 6/7] Reasoning failed: %s", exc)

        # ----------------------------------------------------------
        # Step 6b: Answer generation
        # ----------------------------------------------------------
        t0 = time.time()
        logger.info("[Step 6b/7] Generating answer...")
        try:
            response.generated_answer = self.answer_agent.generate(
                query=user_query,
                reasoning_result=response.reasoning_result,
                multimodal_ctx=response.multimodal_context,
                hierarchical_ctx=response.hierarchical_context,
                adaptive_ctx=response.adaptive_context,
                graph_ctx=response.graph_context,
            )
            logger.info(
                "[Step 6b/7] Answer generation done in %.2fs — confidence=%.2f, answer_length=%d",
                time.time() - t0,
                response.generated_answer.confidence,
                len(response.generated_answer.answer),
            )
        except Exception as exc:
            logger.warning("[Step 6b/7] Answer generation failed: %s", exc)

        # ----------------------------------------------------------
        # Step 7: Verification
        # ----------------------------------------------------------
        t0 = time.time()
        logger.info("[Step 7/7] Verifying answer...")
        try:
            if response.generated_answer:
                response.verification_result = self.verification_agent.verify(
                    query=user_query,
                    answer=response.generated_answer,
                    multimodal_ctx=response.multimodal_context,
                    adaptive_ctx=response.adaptive_context,
                )
                ver = response.verification_result
                logger.info(
                    "[Step 7/7] Verification done in %.2fs — grounded=%s, score=%.2f, issues=%d",
                    time.time() - t0,
                    ver.is_grounded,
                    ver.verification_score,
                    len(ver.issues),
                )
        except Exception as exc:
            logger.warning("[Step 7/7] Verification failed: %s", exc)

        # ----------------------------------------------------------
        # Finalise
        # ----------------------------------------------------------
        response.processing_time = time.time() - pipeline_start
        logger.info(
            "Pipeline complete in %.2fs for query: %s",
            response.processing_time,
            user_query,
        )
        logger.info("=" * 60)
        return response
