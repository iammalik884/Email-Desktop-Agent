import re
import logging
import pickle
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Set, Tuple
import networkx as nx

logger = logging.getLogger(__name__)

@dataclass
class GraphContext:
    entities: List[str] = field(default_factory=list)
    relationships: List[Dict[str, Any]] = field(default_factory=list)
    paths: List[List[str]] = field(default_factory=list)
    facts: List[str] = field(default_factory=list)

class GraphRetrievalAgent:
    def __init__(self, graph_file_path: str = "./knowledge_graph.pkl"):
        self.graph = nx.DiGraph()
        self.graph_file_path = graph_file_path
        # Common NLP/ML terms to recognize as entities
        self.known_entities = {
            "transformer", "attention", "bert", "gpt", "neural network",
            "deep learning", "machine learning", "natural language processing",
            "nlp", "embedding", "tokenization", "fine-tuning", "pre-training",
            "self-attention", "multi-head attention", "encoder", "decoder",
            "feed-forward", "layer normalization", "dropout", "softmax",
            "vocabulary", "token", "sequence", "batch", "gradient",
            "backpropagation", "optimization", "adam", "sgd", "loss",
            "accuracy", "perplexity", "bleu", "rouge", "f1", "precision", "recall"
        }

    def _extract_entities(self, text: str) -> List[str]:
        """
        Extract entities from text:
        1. Match known_entities (case-insensitive)
        2. Match capitalized multi-word phrases (e.g., "Self-Attention Mechanism")
        3. Match acronyms (2-5 uppercase letters)
        Returns deduplicated list.
        """
        found = set()
        text_lower = text.lower()

        # 1. Match known entities (case-insensitive)
        for entity in self.known_entities:
            if entity.lower() in text_lower:
                found.add(entity.lower())

        # 2. Match capitalized multi-word phrases (Title Case, possibly hyphenated)
        cap_pattern = re.compile(r'\b([A-Z][a-z]+(?:[-\s][A-Z][a-z]+)+)\b')
        for match in cap_pattern.finditer(text):
            found.add(match.group(0).lower())

        # 3. Match acronyms (2-5 uppercase letters, not at sentence start confusion)
        acronym_pattern = re.compile(r'\b([A-Z]{2,5})\b')
        for match in acronym_pattern.finditer(text):
            found.add(match.group(0))

        return list(found)

    def _extract_relationships(self, text: str, entities: List[str]) -> List[Tuple[str, str, str]]:
        """
        Extract (entity1, relation, entity2) triples from text.
        Uses patterns like: "X uses Y", "X is based on Y", "X outperforms Y",
        "X consists of Y", "X employs Y", "X relies on Y", "X achieves Y"
        Also: if two entities appear within 50 chars of each other, add "co-occurs" relation.
        Returns list of (source, relation, target) tuples.
        """
        triples = []
        text_lower = text.lower()

        relation_patterns = [
            (r'(\w[\w\s\-]+?)\s+uses\s+([\w\s\-]+?)(?:\s+to|\s+for|\s+in|[,.]|$)', "uses"),
            (r'(\w[\w\s\-]+?)\s+is\s+based\s+on\s+([\w\s\-]+?)(?:[,.]|$)', "is based on"),
            (r'(\w[\w\s\-]+?)\s+outperforms\s+([\w\s\-]+?)(?:[,.]|$)', "outperforms"),
            (r'(\w[\w\s\-]+?)\s+consists\s+of\s+([\w\s\-]+?)(?:[,.]|$)', "consists of"),
            (r'(\w[\w\s\-]+?)\s+employs\s+([\w\s\-]+?)(?:[,.]|$)', "employs"),
            (r'(\w[\w\s\-]+?)\s+relies\s+on\s+([\w\s\-]+?)(?:[,.]|$)', "relies on"),
            (r'(\w[\w\s\-]+?)\s+achieves\s+([\w\s\-]+?)(?:[,.]|$)', "achieves"),
            (r'(\w[\w\s\-]+?)\s+extends\s+([\w\s\-]+?)(?:[,.]|$)', "extends"),
            (r'(\w[\w\s\-]+?)\s+improves\s+([\w\s\-]+?)(?:[,.]|$)', "improves"),
            (r'(\w[\w\s\-]+?)\s+introduces\s+([\w\s\-]+?)(?:[,.]|$)', "introduces"),
        ]

        for pattern, relation in relation_patterns:
            for match in re.finditer(pattern, text_lower):
                src = match.group(1).strip()
                tgt = match.group(2).strip()
                # Only keep if both are reasonably short (not full sentences)
                if src and tgt and len(src) < 60 and len(tgt) < 60:
                    triples.append((src, relation, tgt))

        # Co-occurrence: check if two entities appear within 50 chars of each other
        entity_positions: List[Tuple[str, int]] = []
        for entity in entities:
            for m in re.finditer(re.escape(entity.lower()), text_lower):
                entity_positions.append((entity, m.start()))

        # Sort by position
        entity_positions.sort(key=lambda x: x[1])

        for i in range(len(entity_positions)):
            for j in range(i + 1, len(entity_positions)):
                ent_i, pos_i = entity_positions[i]
                ent_j, pos_j = entity_positions[j]
                if pos_j - pos_i <= 50:
                    if ent_i != ent_j:
                        triples.append((ent_i, "co-occurs", ent_j))
                else:
                    break

        # Deduplicate
        seen = set()
        unique_triples = []
        for triple in triples:
            key = (triple[0], triple[1], triple[2])
            if key not in seen:
                seen.add(key)
                unique_triples.append(triple)

        return unique_triples

    def build_graph(self, documents: list) -> None:
        """
        For each paper dict in documents:
        - Extract entities from abstract, introduction, methodology, results
        - Add entities as nodes with paper metadata
        - Extract relationships and add as edges
        - Add paper node itself connected to its entities
        """
        for doc in documents:
            paper_id = doc.get("id", doc.get("title", str(id(doc))))
            paper_title = doc.get("title", paper_id)

            # Add paper node
            self.graph.add_node(paper_id, type="paper", title=paper_title,
                                authors=doc.get("authors", []),
                                year=doc.get("year", None))

            # Collect text from relevant sections
            sections = []
            for field_name in ["abstract", "introduction", "methodology", "results", "conclusion"]:
                section_text = doc.get(field_name, "")
                if section_text:
                    sections.append(section_text)

            combined_text = " ".join(sections)

            if not combined_text.strip():
                continue

            # Extract entities
            entities = self._extract_entities(combined_text)

            # Add entity nodes and connect to paper
            for entity in entities:
                if entity not in self.graph:
                    self.graph.add_node(entity, type="entity")
                self.graph.add_edge(paper_id, entity, relation="mentions")

            # Extract relationships and add as edges
            triples = self._extract_relationships(combined_text, entities)
            for src, relation, tgt in triples:
                if src not in self.graph:
                    self.graph.add_node(src, type="entity")
                if tgt not in self.graph:
                    self.graph.add_node(tgt, type="entity")
                self.graph.add_edge(src, tgt, relation=relation,
                                    paper=paper_id, paper_title=paper_title)

        logger.info(f"Built graph with {self.graph.number_of_nodes()} nodes "
                    f"and {self.graph.number_of_edges()} edges")

    def retrieve(self, query: str, entities: List[str], hop: int = 2) -> GraphContext:
        """
        1. Find query entities in graph (fuzzy match against node names)
        2. BFS from those nodes up to `hop` hops
        3. Collect all visited nodes as entities
        4. Collect all edges in subgraph as relationships {source, relation, target}
        5. Find all simple paths between found entity pairs (up to length hop+1)
        6. Generate facts: "{source} {relation} {target}" strings
        Returns GraphContext.
        """
        if self.graph.number_of_nodes() == 0:
            logger.warning("Graph is empty; returning empty GraphContext")
            return GraphContext()

        # 1. Find seed nodes via fuzzy matching
        seed_nodes: Set[str] = set()
        all_nodes = list(self.graph.nodes())
        all_nodes_lower = [str(n).lower() for n in all_nodes]

        # Combine query entities + terms extracted from query text itself
        query_entities = list(entities) + self._extract_entities(query)
        query_terms = set(e.lower() for e in query_entities)
        # Also add individual words from the query
        for word in re.findall(r'\b\w{4,}\b', query.lower()):
            query_terms.add(word)

        for term in query_terms:
            for i, node_lower in enumerate(all_nodes_lower):
                if term in node_lower or node_lower in term:
                    seed_nodes.add(all_nodes[i])

        if not seed_nodes:
            logger.info("No matching entities found in graph for query; returning empty GraphContext")
            return GraphContext()

        # 2. BFS from seed nodes up to `hop` hops
        visited: Set[str] = set()
        frontier = set(seed_nodes)

        for _ in range(hop):
            next_frontier: Set[str] = set()
            for node in frontier:
                if node in self.graph:
                    for neighbor in list(self.graph.successors(node)) + list(self.graph.predecessors(node)):
                        if neighbor not in visited:
                            next_frontier.add(neighbor)
            visited.update(frontier)
            frontier = next_frontier - visited

        visited.update(frontier)

        # 3. Collect all visited nodes as entities
        found_entities = list(visited)

        # 4. Collect all edges in subgraph as relationships
        subgraph = self.graph.subgraph(visited)
        relationships = []
        for src, tgt, data in subgraph.edges(data=True):
            relationships.append({
                "source": str(src),
                "relation": data.get("relation", "related_to"),
                "target": str(tgt),
                "paper": data.get("paper", ""),
                "paper_title": data.get("paper_title", ""),
            })

        # 5. Find simple paths between found entity pairs
        paths: List[List[str]] = []
        entity_list = [n for n in visited if self.graph.nodes[n].get("type") == "entity"]
        max_path_length = hop + 1

        # Limit pairs to avoid explosion
        import itertools
        pair_limit = 20
        pairs = list(itertools.combinations(entity_list[:15], 2))[:pair_limit]

        for src_node, tgt_node in pairs:
            try:
                if nx.has_path(subgraph, src_node, tgt_node):
                    for path in nx.all_simple_paths(subgraph, src_node, tgt_node,
                                                     cutoff=max_path_length):
                        paths.append([str(n) for n in path])
                        if len(paths) > 50:
                            break
            except (nx.NetworkXError, nx.NodeNotFound):
                continue
            if len(paths) > 50:
                break

        # 6. Generate facts from relationships
        facts = []
        for rel in relationships:
            fact = f"{rel['source']} {rel['relation']} {rel['target']}"
            facts.append(fact)

        return GraphContext(
            entities=found_entities,
            relationships=relationships,
            paths=paths,
            facts=facts,
        )

    def save_graph(self) -> None:
        """Save graph to pickle file."""
        with open(self.graph_file_path, "wb") as f:
            pickle.dump(self.graph, f)
        logger.info(f"Graph saved to {self.graph_file_path}")

    def load_graph(self) -> bool:
        """Load graph from pickle file. Returns True if successful."""
        try:
            with open(self.graph_file_path, "rb") as f:
                self.graph = pickle.load(f)
            logger.info(f"Graph loaded from {self.graph_file_path}: "
                        f"{self.graph.number_of_nodes()} nodes, "
                        f"{self.graph.number_of_edges()} edges")
            return True
        except FileNotFoundError:
            logger.warning(f"Graph file not found: {self.graph_file_path}")
            return False
        except Exception as e:
            logger.error(f"Failed to load graph: {e}")
            return False
