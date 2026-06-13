import os
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Config:
    # API Keys
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))

    # Model names
    llm_model: str = "claude-sonnet-4-6"
    embedding_model: str = "all-MiniLM-L6-v2"

    # ChromaDB settings
    chroma_persist_dir: str = "./chroma_db"
    chroma_collection_prefix: str = "multirag"

    # Graph DB settings (NetworkX)
    graph_db_type: str = "networkx"
    graph_file_path: str = "./knowledge_graph.pkl"

    # Chunking parameters
    chunk_size: int = 512
    chunk_overlap: int = 64
    doc_level_size: int = 2000
    section_level_size: int = 800
    para_level_size: int = 200

    # RAG strategy thresholds
    simple_query_threshold: float = 0.3
    complex_query_threshold: float = 0.7
    vector_score_threshold: float = 0.5
    keyword_score_threshold: float = 0.3
    hybrid_weight_vector: float = 0.6
    hybrid_weight_keyword: float = 0.4

config = Config()
