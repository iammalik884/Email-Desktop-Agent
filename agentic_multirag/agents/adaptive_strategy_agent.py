"""Adaptive Strategy Agent - dynamically selects retrieval strategy based on query analysis."""

import logging
import math
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum

import chromadb
from chromadb.config import Settings
try:
    from sentence_transformers import SentenceTransformer
    _ST_AVAILABLE = True
except ImportError:
    _ST_AVAILABLE = False
from rank_bm25 import BM25Okapi
import numpy as np

from ..config import config

logger = logging.getLogger(__name__)


class RetrievalStrategy(Enum):
    VECTOR_SEARCH = "vector_search"
    KEYWORD_SEARCH = "keyword_search"
    HYBRID_SEARCH = "hybrid_search"
    GRAPH_RETRIEVAL = "graph_retrieval"
    HIERARCHICAL = "hierarchical"


@dataclass
class AdaptiveContext:
    strategy_used: str
    results: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class AdaptiveStrategyAgent:
    """
    Selects from five retrieval strategies at runtime based on QueryAnalysis:
      - vector_search:   pure semantic similarity via ChromaDB
      - keyword_search:  BM25 term-based scoring
      - hybrid_search:   weighted combination of vector + keyword scores
      - graph_retrieval: falls back to hybrid (handled by dedicated graph agent)
      - hierarchical:    falls back to hybrid (handled by HierarchicalRetrievalAgent)
    """

    def __init__(
        self,
        collection_prefix: str = "multirag_adaptive",
        hybrid_weight_vector: float = 0.6,
        hybrid_weight_keyword: float = 0.4,
    ):
        from agentic_multirag.embedder import build_embedder; self.embedding_model = build_embedder()
        self.client = chromadb.PersistentClient(
            path=config.chromadb_path,
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            f"{collection_prefix}_main",
            metadata={"hnsw:space": "cosine"},
        )
        self.hybrid_weight_vector = hybrid_weight_vector
        self.hybrid_weight_keyword = hybrid_weight_keyword
        self.documents: List[str] = []          # raw text corpus for BM25
        self.doc_metadata: List[Dict] = []      # parallel metadata list
        self.bm25: Optional[BM25Okapi] = None

    # ------------------------------------------------------------------
    # Indexing
    # ------------------------------------------------------------------

    def index_documents(self, documents: list) -> None:
        """Index all text from papers into ChromaDB and build BM25 index."""
        ids: List[str] = []
        texts: List[str] = []
        metas: List[Dict] = []

        for doc in documents:
            paper_id = doc.get("id", "")
            title = doc.get("title", "")

            # Index abstract as its own section
            abstract = doc.get("abstract", "").strip()
            if abstract:
                cid = f"{paper_id}_sec_abstract"
                ids.append(cid)
                texts.append(abstract)
                metas.append({"paper_id": paper_id, "title": title, "section": "abstract"})

            # Index each section
            for section_name, section_text in doc.get("sections", {}).items():
                if not section_text or not section_text.strip():
                    continue
                cid = f"{paper_id}_sec_{section_name}"
                ids.append(cid)
                texts.append(section_text.strip())
                metas.append({"paper_id": paper_id, "title": title, "section": section_name})

        if ids:
            embeddings = self.embedding_model.encode(texts, show_progress_bar=False).tolist()
            for i in range(0, len(ids), 100):
                self.collection.upsert(
                    ids=ids[i : i + 100],
                    embeddings=embeddings[i : i + 100],
                    documents=texts[i : i + 100],
                    metadatas=metas[i : i + 100],
                )

        # Store corpus for BM25
        self.documents = texts
        self.doc_metadata = metas
        self._build_bm25()

        logger.info("AdaptiveStrategyAgent indexed %d sections.", len(ids))

    # ------------------------------------------------------------------
    # BM25
    # ------------------------------------------------------------------

    def _build_bm25(self) -> None:
        """Tokenize self.documents and build a BM25Okapi index."""
        if not self.documents:
            self.bm25 = None
            return
        tokenized = [doc.lower().split() for doc in self.documents]
        self.bm25 = BM25Okapi(tokenized)
        logger.debug("BM25 index built over %d documents.", len(self.documents))

    # ------------------------------------------------------------------
    # Individual search strategies
    # ------------------------------------------------------------------

    def vector_search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Encode query, search ChromaDB, return list of {content, source, score}."""
        if self.collection.count() == 0:
            logger.debug("vector_search: collection is empty.")
            return []

        safe_k = min(top_k, self.collection.count())
        query_embedding = self.embedding_model.encode(
            [query], show_progress_bar=False
        ).tolist()
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=safe_k,
            include=["documents", "metadatas", "distances"],
        )

        items: List[Dict[str, Any]] = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            items.append({
                "content": doc,
                "source": meta.get("title", meta.get("paper_id", "")),
                "score": float(round(1.0 - dist, 4)),
            })
        return items

    def keyword_search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Use BM25 to score all documents, return top_k with normalised scores."""
        if not self.bm25 or not self.documents:
            logger.debug("keyword_search: BM25 not initialised, falling back to vector search.")
            return self.vector_search(query, top_k)

        tokens = query.lower().split()
        scores: np.ndarray = self.bm25.get_scores(tokens)

        max_score = float(scores.max()) if scores.max() > 0 else 1.0
        top_indices = np.argsort(scores)[::-1][:top_k]

        items: List[Dict[str, Any]] = []
        for idx in top_indices:
            raw_score = float(scores[idx])
            if raw_score <= 0:
                continue
            meta = self.doc_metadata[idx]
            items.append({
                "content": self.documents[idx],
                "source": meta.get("title", meta.get("paper_id", "")),
                "score": float(round(raw_score / max_score, 4)),
            })
        return items

    def hybrid_search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Combine vector and keyword results with weighted scores.

        hybrid_score = weight_vector * vector_score + weight_keyword * keyword_score
        """
        vec_results = self.vector_search(query, top_k=top_k * 2)
        kw_results = self.keyword_search(query, top_k=top_k * 2)

        # Merge by content (use first 200 chars as key to avoid float precision drift)
        combined: Dict[str, Dict[str, Any]] = {}

        for r in vec_results:
            key = r["content"][:200]
            combined[key] = {
                "content": r["content"],
                "source": r["source"],
                "score": self.hybrid_weight_vector * r["score"],
            }

        for r in kw_results:
            key = r["content"][:200]
            if key in combined:
                combined[key]["score"] += self.hybrid_weight_keyword * r["score"]
            else:
                combined[key] = {
                    "content": r["content"],
                    "source": r["source"],
                    "score": self.hybrid_weight_keyword * r["score"],
                }

        sorted_results = sorted(
            combined.values(), key=lambda x: x["score"], reverse=True
        )
        # Round final scores
        for item in sorted_results:
            item["score"] = float(round(item["score"], 4))

        return sorted_results[:top_k]

    # ------------------------------------------------------------------
    # Main retrieve interface
    # ------------------------------------------------------------------

    def retrieve(
        self,
        query: str,
        query_analysis=None,
        top_k: int = 5,
    ) -> AdaptiveContext:
        """
        Select and execute retrieval strategy based on query_analysis.

        If query_analysis is None or has no recommended_strategies, defaults
        to hybrid_search.  graph_retrieval and hierarchical are delegated to
        their own agents; here we fall back to hybrid_search for those.
        """
        strategy = RetrievalStrategy.HYBRID_SEARCH  # safe default

        if query_analysis is not None:
            recommended: List[str] = getattr(
                query_analysis, "recommended_strategies", []
            )
            if recommended:
                # Pick first recognised strategy, skipping delegated ones
                for s in recommended:
                    try:
                        strat = RetrievalStrategy(s)
                        if strat in (
                            RetrievalStrategy.GRAPH_RETRIEVAL,
                            RetrievalStrategy.HIERARCHICAL,
                        ):
                            # Cannot execute here; fall through to next
                            continue
                        strategy = strat
                        break
                    except ValueError:
                        continue
                else:
                    # All recommended strategies were delegated types
                    strategy = RetrievalStrategy.HYBRID_SEARCH

        strategy_name = strategy.value

        if strategy == RetrievalStrategy.VECTOR_SEARCH:
            results = self.vector_search(query, top_k)
        elif strategy == RetrievalStrategy.KEYWORD_SEARCH:
            results = self.keyword_search(query, top_k)
        else:
            # HYBRID_SEARCH (and fallbacks)
            results = self.hybrid_search(query, top_k)
            strategy_name = RetrievalStrategy.HYBRID_SEARCH.value

        meta: Dict[str, Any] = {"top_k": top_k}
        if query_analysis is not None:
            meta["query_type"] = getattr(query_analysis, "query_type", "")
            meta["complexity"] = getattr(query_analysis, "complexity", "")
            meta["reasoning"] = getattr(query_analysis, "reasoning", "")

        logger.debug(
            "AdaptiveStrategyAgent: strategy=%s results=%d", strategy_name, len(results)
        )
        return AdaptiveContext(
            strategy_used=strategy_name,
            results=results,
            metadata=meta,
        )

    def is_indexed(self) -> bool:
        """Return True if any content has been indexed."""
        return self.collection.count() > 0
