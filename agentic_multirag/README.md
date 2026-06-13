# Agentic Multi-RAG: Research Paper Analysis System

An end-to-end agentic pipeline that combines **four advanced RAG strategies** (Multimodal, Hierarchical, Adaptive, Graph) with a multi-agent architecture to intelligently retrieve and reason over academic research papers.

---

## Application Domain

**Research Paper Analysis** — the system ingests AI/ML research papers (PDFs represented as structured JSON with text sections, tables, and figure descriptions) and answers complex queries by orchestrating multiple specialized retrieval agents.

### Data Sources
| Modality | Content | Storage |
|----------|---------|---------|
| Text     | Abstracts, sections (intro/methodology/results/conclusion) | ChromaDB vector store |
| Tables   | Model benchmarks, hyperparameter comparisons | ChromaDB (modality=table) |
| Images   | Figure/architecture diagram descriptions | ChromaDB (modality=image) |
| Knowledge Graph | Entity relationships (CITES, USES_METHOD, INTRODUCES) | NetworkX DiGraph |

---

## Architecture

```
                        ┌─────────────────────────────────────────────────────┐
                        │              AGENTIC MULTI-RAG PIPELINE              │
                        └─────────────────────────────────────────────────────┘
                                               │
                              ┌────────────────▼────────────────┐
                              │    1. Query Understanding Agent  │
                              │  Complexity · Type · Entities    │
                              │  → Recommends retrieval strategy │
                              └────────────────┬────────────────┘
                                               │
              ┌────────────────────────────────┼────────────────────────────────┐
              ▼                                ▼                                ▼
  ┌───────────────────┐          ┌─────────────────────┐          ┌────────────────────┐
  │  2. Multimodal    │          │ 3. Hierarchical      │          │ 4. Adaptive         │
  │  Retrieval Agent  │          │  Retrieval Agent     │          │  Strategy Agent     │
  │  text+image+table │          │  doc→section         │          │  vector/keyword/    │
  │  ChromaDB (3 cols)│          │  →para→chunk         │          │  hybrid search      │
  └───────────────────┘          └─────────────────────┘          └────────────────────┘
              │                                │                                │
              │                    ┌───────────┴──────────┐                    │
              │                    ▼                       │                    │
              │         ┌────────────────────┐             │                    │
              │         │  5. Graph Retrieval │             │                    │
              │         │     Agent           │             │                    │
              │         │  NetworkX KG        │             │                    │
              │         │  entity-hop BFS     │             │                    │
              │         └────────────────────┘             │                    │
              └─────────────────────┬──────────────────────┘────────────────────┘
                                    │  (all retrieved contexts)
                        ┌───────────▼──────────────┐
                        │   6. Reasoning Agent      │
                        │  Chain-of-thought over    │
                        │  combined evidence        │
                        └───────────┬──────────────┘
                                    │
                        ┌───────────▼──────────────┐
                        │  7. Answer Generation     │
                        │  Agent  (Claude API)      │
                        │  Grounded, cited answer   │
                        └───────────┬──────────────┘
                                    │
                        ┌───────────▼──────────────┐
                        │  8. Verification Agent   │
                        │  Factual grounding check │
                        │  Hallucination detection │
                        └──────────────────────────┘
```

---

## Agents & Responsibilities

| # | Agent | Responsibility |
|---|-------|---------------|
| 1 | **Query Understanding** | Classifies query complexity (simple/medium/complex), type (factual/comparative/relational/analytical), extracts named entities, recommends retrieval strategies |
| 2 | **Multimodal Retrieval** | Retrieves text sections, image/figure descriptions, and table data from separate ChromaDB collections using semantic similarity |
| 3 | **Hierarchical Retrieval** | Coarse-to-fine retrieval: document-level → section-level → paragraph-level → chunk-level, narrowing to the most relevant paper first |
| 4 | **Adaptive Strategy** | Dynamically selects between vector search, keyword (BM25) search, or hybrid search based on query analysis; executes the selected strategy |
| 5 | **Graph Retrieval** | Builds a NetworkX knowledge graph of entities and relationships; performs BFS traversal from query-matched seed entities to find related facts |
| 6 | **Reasoning** | Synthesizes evidence from all retrieval contexts using chain-of-thought prompting; identifies key findings and confidence |
| 7 | **Answer Generation** | Produces a structured, grounded answer with citations using Claude; includes direct answer, supporting evidence, and source citations |
| 8 | **Verification** | Cross-checks the generated answer against retrieved evidence; detects unsupported claims; assigns a verification score |

---

## RAG Component Comparison

| Dimension | Multimodal RAG | Hierarchical RAG | Adaptive RAG | Graph RAG |
|-----------|----------------|------------------|--------------|-----------|
| **What it retrieves** | Text + images + tables | Fine-grained chunks after broad filtering | Context-appropriate chunks | Entity relationships & facts |
| **Best for** | Queries needing figures or benchmarks | Long-document navigation | General queries of any type | "How does X relate to Y?" questions |
| **Retrieval method** | Cosine similarity per modality collection | 4-level coarse-to-fine vector search | BM25 / vector / hybrid (auto-selected) | BFS graph traversal from seed entities |
| **Indexing** | 3 ChromaDB collections (text/image/table) | 4 ChromaDB collections (doc/sec/para/chunk) | 1 ChromaDB collection + BM25 in-memory | NetworkX DiGraph (pickle serialized) |
| **Unique strength** | Cross-modal grounding | Precision in long documents | Adapts to query intent at runtime | Relationship reasoning |

---

## Installation

```bash
cd agentic_multirag
pip install -r requirements.txt
```

Set your API key:
```bash
export ANTHROPIC_API_KEY="your-key-here"
```

> **Offline mode**: If `sentence-transformers` cannot download `all-MiniLM-L6-v2` (no internet),  
> the system automatically falls back to a HashingVectorizer-based embedder (128-dim).  
> All retrieval still works; semantic similarity quality is reduced.

---

## Usage

### Run the demo
```bash
cd /path/to/Email-Desktop-Agent
python -m agentic_multirag.demo
```

### Programmatic API
```python
from agentic_multirag.pipeline import AgenticMultiRAGPipeline
from agentic_multirag.data.sample_papers.sample_data import get_sample_papers

pipeline = AgenticMultiRAGPipeline()
pipeline.ingest_documents(get_sample_papers())

response = pipeline.query("How does attention mechanism work in Transformers?")
print(response.generated_answer.answer)
print("Verified:", response.verification_result.is_grounded)
```

---

## Sample Query Walkthrough

**Query**: *"How does BERT's pre-training compare to GPT's approach?"*

1. **Query Understanding** → `comparative`, complexity: `complex`, strategies: `["hybrid_search", "graph_retrieval"]`
2. **Multimodal** → Retrieves BERT/GPT methodology sections + model-size comparison table
3. **Hierarchical** → Narrows to paper-001 & paper-002 at document level, then drills to methodology sections
4. **Adaptive** → Selects hybrid search; finds high-BM25-score chunks containing "pre-training" and "bidirectional"
5. **Graph** → Finds `BERT --[RELATED_TO]--> GPT` edges via shared concept nodes
6. **Reasoning** → Synthesizes: "BERT uses masked LM (bidirectional); GPT uses causal LM (unidirectional)"
7. **Answer** → Structured response with citations to both papers
8. **Verification** → Score: 0.91 — all claims grounded in retrieved evidence

---

## Limitations

- **Embedder quality**: The offline HashEmbedder (TF-IDF hashing) has lower semantic precision than `all-MiniLM-L6-v2`; retrieval relevance degrades for nuanced queries
- **Graph scale**: Knowledge graph construction is regex-based; misses implicit relationships not expressed through explicit patterns
- **No true PDF ingestion**: Current demo uses structured synthetic data; real PDF parsing (tables, figures via OCR/vision models) is not yet implemented
- **Context window**: Very long papers may lose information during chunking; a smarter sliding-window with contextual headers would help

## Future Improvements

- Integrate real PDF parsing (PyMuPDF + Docling for layout, Tesseract for scanned PDFs)
- Add a vision model (Claude 3.5 or LLaVA) for true image understanding instead of descriptions
- Replace regex entity extraction with an NER model (spaCy or fine-tuned BERT-NER)
- Cache BM25 and embeddings on disk to avoid re-indexing on restart
- Add a web search agent for queries that require up-to-date information beyond the corpus
- Implement re-ranking (cross-encoder) to improve top-k retrieval precision
