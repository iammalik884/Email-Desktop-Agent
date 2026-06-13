"""Multimodal Retrieval Agent - retrieves text, image, and table content from ChromaDB collections."""

import logging
from dataclasses import dataclass, field
from typing import List, Optional

import chromadb
try:
    from sentence_transformers import SentenceTransformer
    _ST_AVAILABLE = True
except ImportError:
    _ST_AVAILABLE = False

logger = logging.getLogger(__name__)


@dataclass
class MultimodalContext:
    texts: List[dict] = field(default_factory=list)   # {content, source, score}
    images: List[dict] = field(default_factory=list)  # {content, source, score}
    tables: List[dict] = field(default_factory=list)  # {content, source, score}


class MultimodalRetrievalAgent:
    def __init__(self, collection_prefix: str = "multirag_mm"):
        self.collection_prefix = collection_prefix
        self.client = chromadb.Client()
        from agentic_multirag.embedder import build_embedder; self.model = build_embedder()

        self.text_collection = self.client.get_or_create_collection(
            name=f"{collection_prefix}_text"
        )
        self.image_collection = self.client.get_or_create_collection(
            name=f"{collection_prefix}_images"
        )
        self.table_collection = self.client.get_or_create_collection(
            name=f"{collection_prefix}_tables"
        )

    # ------------------------------------------------------------------
    # Indexing
    # ------------------------------------------------------------------

    def index_documents(self, documents: list) -> None:
        """Index a list of paper documents into the three collections."""
        for doc in documents:
            paper_id = doc.get("paper_id", doc.get("id", "unknown"))
            self._index_text_sections(paper_id, doc)
            self._index_tables(paper_id, doc)
            self._index_figures(paper_id, doc)

    def _index_text_sections(self, paper_id: str, doc: dict) -> None:
        raw_sections = doc.get("sections", {})
        if isinstance(raw_sections, dict):
            section_items = list(raw_sections.items())
        elif isinstance(raw_sections, list):
            section_items = [
                (s.get("section_name", s.get("title", f"sec_{i}")), s.get("content", s.get("text", "")))
                for i, s in enumerate(raw_sections)
            ]
        else:
            section_items = []
        if not section_items:
            text = doc.get("text", doc.get("abstract", ""))
            if text:
                section_items = [("text", text)]

        texts, ids, metadatas = [], [], []
        for i, (sec_name, content) in enumerate(section_items):
            if not content:
                continue
            texts.append(content)
            ids.append(f"doc_{paper_id}_section_{i}")
            metadatas.append({"source": paper_id, "section": str(sec_name)})

        if texts:
            embeddings = self.model.encode(texts)
            self.text_collection.add(
                ids=ids,
                embeddings=[e.tolist() for e in embeddings],
                documents=texts,
                metadatas=metadatas,
            )

    def _index_tables(self, paper_id: str, doc: dict) -> None:
        tables = doc.get("tables", [])
        texts, ids, metadatas = [], [], []
        for i, table in enumerate(tables):
            # Represent table as a textual description
            caption = table.get("caption", "")
            data = table.get("data", table.get("content", ""))
            description = f"Table: {caption}\n{data}" if caption else str(data)
            if not description.strip():
                continue
            texts.append(description)
            ids.append(f"doc_{paper_id}_table_{i}")
            metadatas.append({"source": paper_id, "table_index": str(i)})

        if texts:
            embeddings = self.model.encode(texts)
            self.table_collection.add(
                ids=ids,
                embeddings=[e.tolist() for e in embeddings],
                documents=texts,
                metadatas=metadatas,
            )

    def _index_figures(self, paper_id: str, doc: dict) -> None:
        figures = doc.get("figures", doc.get("images", []))
        texts, ids, metadatas = [], [], []
        for i, figure in enumerate(figures):
            caption = figure.get("caption", "")
            description = figure.get("description", figure.get("alt_text", ""))
            content = f"Figure: {caption}\n{description}" if caption else description
            if not content.strip():
                continue
            texts.append(content)
            ids.append(f"doc_{paper_id}_figure_{i}")
            metadatas.append({"source": paper_id, "figure_index": str(i)})

        if texts:
            embeddings = self.model.encode(texts)
            self.image_collection.add(
                ids=ids,
                embeddings=[e.tolist() for e in embeddings],
                documents=texts,
                metadatas=metadatas,
            )

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    def retrieve(
        self,
        query: str,
        modalities: Optional[List[str]] = None,
        top_k: int = 3,
    ) -> MultimodalContext:
        if modalities is None:
            modalities = ["text", "image", "table"]

        query_embedding = self.model.encode([query])[0]
        context = MultimodalContext()

        if "text" in modalities:
            context.texts = self._query_collection(
                self.text_collection, query_embedding, top_k
            )

        if "image" in modalities:
            context.images = self._query_collection(
                self.image_collection, query_embedding, top_k
            )

        if "table" in modalities:
            context.tables = self._query_collection(
                self.table_collection, query_embedding, top_k
            )

        return context

    def _query_collection(
        self, collection: chromadb.Collection, embedding, top_k: int
    ) -> List[dict]:
        """Query a ChromaDB collection, returning an empty list if it has no documents."""
        try:
            count = collection.count()
        except Exception:
            count = 0

        if count == 0:
            return []

        n_results = min(top_k, count)
        try:
            results = collection.query(
                query_embeddings=[embedding.tolist()],
                n_results=n_results,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as exc:
            logger.warning("ChromaDB query failed: %s", exc)
            return []

        items = []
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for doc, meta, dist in zip(documents, metadatas, distances):
            # Convert distance to a similarity score (cosine distance -> similarity)
            score = float(1.0 - dist) if dist is not None else 0.0
            items.append(
                {
                    "content": doc,
                    "source": meta.get("source", "unknown") if meta else "unknown",
                    "score": score,
                }
            )

        return items
