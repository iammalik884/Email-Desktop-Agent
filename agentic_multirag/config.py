import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

DEFAULT_LLM_MODEL = "claude-sonnet-4-6"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

CHROMADB_PATH = os.path.join(os.path.dirname(__file__), "chroma_db")
COLLECTION_TEXT = "text_chunks"
COLLECTION_IMAGES = "image_descriptions"
COLLECTION_TABLES = "table_data"
COLLECTION_DOC_LEVEL = "doc_level"
COLLECTION_SECTION_LEVEL = "section_level"
COLLECTION_PARA_LEVEL = "para_level"
COLLECTION_CHUNK_LEVEL = "chunk_level"

GRAPH_SAVE_PATH = os.path.join(os.path.dirname(__file__), "knowledge_graph.pkl")

CHUNK_SIZE = 512
CHUNK_OVERLAP = 64
DOC_LEVEL_SIZE = 2000
SECTION_LEVEL_SIZE = 800
PARA_LEVEL_SIZE = 200

VECTOR_SCORE_THRESHOLD = 0.7
KEYWORD_SCORE_THRESHOLD = 0.3
HYBRID_ALPHA = 0.5
MAX_GRAPH_HOPS = 2
TOP_K_RESULTS = 5

@dataclass
class RAGConfig:
    anthropic_api_key: str = field(default_factory=lambda: ANTHROPIC_API_KEY)
    openai_api_key: str = field(default_factory=lambda: OPENAI_API_KEY)
    llm_model: str = DEFAULT_LLM_MODEL
    embedding_model: str = EMBEDDING_MODEL
    chromadb_path: str = CHROMADB_PATH
    chunk_size: int = CHUNK_SIZE
    chunk_overlap: int = CHUNK_OVERLAP
    doc_level_size: int = DOC_LEVEL_SIZE
    section_level_size: int = SECTION_LEVEL_SIZE
    para_level_size: int = PARA_LEVEL_SIZE
    vector_threshold: float = VECTOR_SCORE_THRESHOLD
    keyword_threshold: float = KEYWORD_SCORE_THRESHOLD
    hybrid_alpha: float = HYBRID_ALPHA
    max_graph_hops: int = MAX_GRAPH_HOPS
    top_k: int = TOP_K_RESULTS
    graph_save_path: str = field(default_factory=lambda: GRAPH_SAVE_PATH)

DEFAULT_CONFIG = RAGConfig()

# Aliases for backward compatibility
config = DEFAULT_CONFIG
Config = RAGConfig

