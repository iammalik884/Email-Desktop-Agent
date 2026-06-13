"""Hierarchical Retrieval Agent - coarse-to-fine retrieval across document, section, paragraph, and chunk levels."""

import logging
import uuid
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

import chromadb
from chromadb.config import Settings
try:
    from sentence_transformers import SentenceTransformer
    _ST_AVAILABLE = True
except ImportError:
    _ST_AVAILABLE = False

from ..config import config

logger = logging.getLogger(__name__)


@dataclass
class HierarchicalContext:
    doc_results: List[Dict[str, Any]] = field(default_factory=list)
    section_results: List[Dict[str, Any]] = field(default_factory=list)
    para_results: List[Dict[str, Any]] = field(default_factory=list)
    chunk_results: List[Dict[str, Any]] = field(default_factory=list)


class HierarchicalRetrievalAgent:
    """
    Indexes and retrieves documents at four granularity levels:
      doc      -> full abstract + introduction concatenated
      section  -> each named section individually
      para     -> ~200-word paragraphs split from each section
      chunk    -> ~100-word overlapping chunks with 20-word overlap
    """

    def __init__(self, collection_prefix: str = "multirag_hier"):
        from agentic_multirag.embedder import build_embedder; self.embedding_model = build_embedder()
        self.client = chromadb.PersistentClient(
            path=config.chromadb_path,
            settings=Settings(anonymized_telemetry=False),
        )
        prefix = collection_prefix
        self.doc_collection = self.client.get_or_create_collection(
            f"{prefix}_doc", metadata={"hnsw:space": "cosine"}
        )
        self.section_collection = self.client.get_or_create_collection(
            f"{prefix}_section", metadata={"hnsw:space": "cosine"}
        )
        self.para_collection = self.client.get_or_create_collection(
            f"{prefix}_para", metadata={"hnsw:space": "cosine"}
        )
        self.chunk_collection = self.client.get_or_create_collection(
            f"{prefix}_chunk", metadata={"hnsw:space": "cosine"}
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _chunk_text(self, text: str, size: int, overlap: int) -> List[str]:
        """Split text into overlapping chunks of approximately `size` words."""
        words = text.split()
        if not words:
            return []
        chunks: List[str] = []
        start = 0
        while start < len(words):
            end = min(start + size, len(words))
            chunks.append(" ".join(words[start:end]))
            if end == len(words):
                break
            start += size - overlap
        return chunks

    def _upsert_batch(
        self,
        collection,
        ids: List[str],
        texts: List[str],
        metadatas: List[Dict],
    ) -> None:
        """Embed texts and upsert into a ChromaDB collection in batches of 100."""
        if not ids:
            return
        embeddings = self.embedding_model.encode(texts, show_progress_bar=False).tolist()
        for i in range(0, len(ids), 100):
            collection.upsert(
                ids=ids[i : i + 100],
                embeddings=embeddings[i : i + 100],
                documents=texts[i : i + 100],
                metadatas=metadatas[i : i + 100],
            )

    # ------------------------------------------------------------------
    # Indexing
    # ------------------------------------------------------------------

    def index_documents(self, documents: list) -> None:
        """Index all papers at four hierarchical granularity levels."""
        doc_ids, doc_texts, doc_metas = [], [], []
        sec_ids, sec_texts, sec_metas = [], [], []
        par_ids, par_texts, par_metas = [], [], []
        chk_ids, chk_texts, chk_metas = [], [], []

        for doc in documents:
            paper_id = doc.get("id", str(uuid.uuid4()))
            title = doc.get("title", "")
            sections: Dict[str, str] = doc.get("sections", {})
            abstract: str = doc.get("abstract", "")

            # ---- Document level -----------------------------------------
            # Combine abstract + introduction (or first available section)
            intro = sections.get("introduction", sections.get("intro", ""))
            doc_text = " ".join(filter(None, [abstract, intro])).strip()
            if not doc_text:
                doc_text = abstract or title

            doc_ids.append(f"{paper_id}_doc")
            doc_texts.append(doc_text)
            doc_metas.append({
                "paper_id": paper_id,
                "title": title,
                "level": "document",
            })

            # ---- Section level ------------------------------------------
            # Always include abstract as its own section
            all_sections: Dict[str, str] = {"abstract": abstract, **sections}
            for section_name, section_text in all_sections.items():
                if not section_text or not section_text.strip():
                    continue
                sec_ids.append(f"{paper_id}_sec_{section_name}")
                sec_texts.append(section_text.strip())
                sec_metas.append({
                    "paper_id": paper_id,
                    "title": title,
                    "level": "section",
                    "section": section_name,
                })

                # ---- Paragraph level ------------------------------------
                # ~200-word paragraphs, no overlap
                para_chunks = self._chunk_text(section_text, size=200, overlap=0)
                for p_idx, para in enumerate(para_chunks):
                    if not para.strip():
                        continue
                    par_ids.append(f"{paper_id}_sec_{section_name}_para_{p_idx}")
                    par_texts.append(para)
                    par_metas.append({
                        "paper_id": paper_id,
                        "title": title,
                        "level": "paragraph",
                        "section": section_name,
                        "para_index": p_idx,
                    })

                # ---- Chunk level ----------------------------------------
                # ~100-word chunks with 20-word overlap
                word_chunks = self._chunk_text(section_text, size=100, overlap=20)
                for c_idx, chunk in enumerate(word_chunks):
                    if not chunk.strip():
                        continue
                    chk_ids.append(f"{paper_id}_sec_{section_name}_chunk_{c_idx}")
                    chk_texts.append(chunk)
                    chk_metas.append({
                        "paper_id": paper_id,
                        "title": title,
                        "level": "chunk",
                        "section": section_name,
                        "chunk_index": c_idx,
                    })

        self._upsert_batch(self.doc_collection, doc_ids, doc_texts, doc_metas)
        self._upsert_batch(self.section_collection, sec_ids, sec_texts, sec_metas)
        self._upsert_batch(self.para_collection, par_ids, par_texts, par_metas)
        self._upsert_batch(self.chunk_collection, chk_ids, chk_texts, chk_metas)

        logger.info(
            "Indexed %d docs | %d sections | %d paragraphs | %d chunks",
            len(doc_ids),
            len(sec_ids),
            len(par_ids),
            len(chk_ids),
        )

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    def _query_collection(
        self,
        collection,
        query_embedding: List[List[float]],
        top_k: int,
        level: str,
    ) -> List[Dict[str, Any]]:
        """Query a single collection and return normalised result dicts."""
        if collection.count() == 0:
            logger.debug("Collection for level '%s' is empty, skipping.", level)
            return []

        safe_k = min(top_k, collection.count())
        results = collection.query(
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
                "level": level,
                "metadata": meta,
            })
        return items

    def retrieve(
        self,
        query: str,
        start_level: str = "document",
        top_k: int = 3,
    ) -> HierarchicalContext:
        """
        Coarse-to-fine retrieval across all four levels.

        All four levels are queried so the caller receives the full
        picture at every granularity.  `start_level` is kept for API
        compatibility but does not restrict which levels are searched.
        """
        query_embedding = self.embedding_model.encode(
            [query], show_progress_bar=False
        ).tolist()
        ctx = HierarchicalContext()

        ctx.doc_results = self._query_collection(
            self.doc_collection, query_embedding, top_k, "document"
        )
        ctx.section_results = self._query_collection(
            self.section_collection, query_embedding, top_k, "section"
        )
        ctx.para_results = self._query_collection(
            self.para_collection, query_embedding, top_k, "paragraph"
        )
        ctx.chunk_results = self._query_collection(
            self.chunk_collection, query_embedding, top_k, "chunk"
        )

        logger.debug(
            "Hierarchical retrieve: doc=%d sec=%d para=%d chunk=%d",
            len(ctx.doc_results),
            len(ctx.section_results),
            len(ctx.para_results),
            len(ctx.chunk_results),
        )
        return ctx

    def is_indexed(self) -> bool:
        """Return True if any content has been indexed."""
        return self.doc_collection.count() > 0
