import os
import threading
from typing import Any

from neo4j import GraphDatabase


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Neo4jStore:
    def __init__(self) -> None:
        uri = os.getenv("NEO4J_URI")
        username = os.getenv("NEO4J_USERNAME")
        password = os.getenv("NEO4J_PASSWORD")
        if not uri or not username or not password:
            raise RuntimeError("Missing Neo4j credentials: NEO4J_URI/NEO4J_USERNAME/NEO4J_PASSWORD")

        self.database = os.getenv("NEO4J_DATABASE", "neo4j")
        self.vector_index_name = os.getenv("NEO4J_VECTOR_INDEX", "chunk_embedding_index")
        self.vector_property = os.getenv("NEO4J_VECTOR_PROPERTY", "embedding")
        self.embedding_dimensions = int(os.getenv("EMBEDDING_DIMENSIONS", "1536"))
        encrypted = _env_bool("NEO4J_ENCRYPTED", default=uri.startswith("neo4j+s://") or uri.startswith("bolt+s://"))

        self.driver = GraphDatabase.driver(
            uri,
            auth=(username, password),
            encrypted=encrypted,
        )
        self.driver.verify_connectivity()

    def close(self) -> None:
        self.driver.close()

    def ensure_schema(self) -> None:
        with self.driver.session(database=self.database) as session:
            session.run("CREATE CONSTRAINT case_id_unique IF NOT EXISTS FOR (c:Case) REQUIRE c.case_id IS UNIQUE")
            session.run("CREATE CONSTRAINT doc_id_unique IF NOT EXISTS FOR (d:Document) REQUIRE d.doc_id IS UNIQUE")
            session.run("CREATE CONSTRAINT chunk_id_unique IF NOT EXISTS FOR (c:Chunk) REQUIRE c.chunk_id IS UNIQUE")
            session.run("CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (e:Entity) REQUIRE e.entity_id IS UNIQUE")
            session.run("CREATE TEXT INDEX entity_value_text IF NOT EXISTS FOR (e:Entity) ON (e.value)")
            session.run("CREATE TEXT INDEX entity_normalized_text IF NOT EXISTS FOR (e:Entity) ON (e.normalized)")
            session.run("CREATE TEXT INDEX document_filename_text IF NOT EXISTS FOR (d:Document) ON (d.filename)")
            session.run(
                f"""
                CREATE VECTOR INDEX {self.vector_index_name} IF NOT EXISTS
                FOR (c:Chunk) ON c.{self.vector_property}
                OPTIONS {{indexConfig: {{`vector.dimensions`: {self.embedding_dimensions}, `vector.similarity_function`: 'cosine'}}}}
                """
            )

    def upsert_case(self, case_id: str, topic: str = "") -> None:
        with self.driver.session(database=self.database) as session:
            if topic:
                session.run(
                    """
                    MERGE (c:Case {case_id: $case_id})
                    ON CREATE SET c.created_at = datetime(), c.status = 'active'
                    SET c.topic = $topic, c.last_updated = datetime()
                    """,
                    case_id=case_id,
                    topic=topic,
                )
            else:
                session.run(
                    """
                    MERGE (c:Case {case_id: $case_id})
                    ON CREATE SET c.created_at = datetime(), c.status = 'active'
                    """,
                    case_id=case_id,
                )

    def upsert_document(self, case_id: str, doc_id: str, filename: str, mime_type: str, source: str = "upload") -> None:
        with self.driver.session(database=self.database) as session:
            session.run(
                """
                MERGE (c:Case {case_id: $case_id})
                ON CREATE SET c.created_at = datetime(), c.status = 'active'
                MERGE (d:Document {doc_id: $doc_id})
                SET d.case_id = $case_id,
                    d.filename = $filename,
                    d.mime_type = $mime_type,
                    d.source = $source,
                    d.updated_at = datetime()
                MERGE (c)-[:HAS_DOCUMENT]->(d)
                """,
                case_id=case_id,
                doc_id=doc_id,
                filename=filename,
                mime_type=mime_type,
                source=source,
            )

    def upsert_chunk(
        self,
        case_id: str,
        doc_id: str,
        chunk_id: str,
        text: str,
        embedding: list[float],
        offset: int,
        page: int = 0,
    ) -> None:
        query = """
                MATCH (d:Document {doc_id: $doc_id})
                MERGE (c:Chunk {chunk_id: $chunk_id})
                SET c.case_id = $case_id,
                    c.doc_id = $doc_id,
                    c.text = $text,
                    c.offset = $offset,
                    c.page = $page,
                    c.updated_at = datetime()
                SET c.__VECTOR_PROPERTY__ = $embedding
                MERGE (d)-[:HAS_CHUNK]->(c)
                """.replace("__VECTOR_PROPERTY__", self.vector_property)
        with self.driver.session(database=self.database) as session:
            session.run(
                query,
                case_id=case_id,
                doc_id=doc_id,
                chunk_id=chunk_id,
                text=text,
                embedding=embedding,
                offset=offset,
                page=page,
            )

    def upsert_chunks_bulk(
        self,
        case_id: str,
        doc_id: str,
        items: list[dict[str, Any]],
    ) -> None:
        """Bulk upsert chunks for a document using UNWIND."""
        if not items:
            return
        query = """
                MATCH (d:Document {doc_id: $doc_id})
                UNWIND $items AS item
                MERGE (c:Chunk {chunk_id: item.chunk_id})
                SET c.case_id = $case_id,
                    c.doc_id = $doc_id,
                    c.text = item.text,
                    c.offset = item.offset,
                    c.page = item.page,
                    c.updated_at = datetime()
                SET c.__VECTOR_PROPERTY__ = item.embedding
                MERGE (d)-[:HAS_CHUNK]->(c)
                """.replace("__VECTOR_PROPERTY__", self.vector_property)
        with self.driver.session(database=self.database) as session:
            session.run(
                query,
                case_id=case_id,
                doc_id=doc_id,
                items=items,
            )

    def upsert_entity_mention(
        self,
        case_id: str,
        chunk_id: str,
        entity_id: str,
        entity_type: str,
        value: str,
        normalized: str,
        confidence: float,
    ) -> None:
        with self.driver.session(database=self.database) as session:
            session.run(
                """
                MATCH (c:Chunk {chunk_id: $chunk_id})
                MERGE (e:Entity {entity_id: $entity_id})
                SET e.case_id = $case_id,
                    e.type = $entity_type,
                    e.value = $value,
                    e.normalized = $normalized,
                    e.confidence = $confidence,
                    e.updated_at = datetime()
                MERGE (c)-[:MENTIONS]->(e)
                """,
                case_id=case_id,
                chunk_id=chunk_id,
                entity_id=entity_id,
                entity_type=entity_type,
                value=value,
                normalized=normalized,
                confidence=confidence,
            )

    def upsert_entity_mentions_bulk(self, case_id: str, items: list[dict[str, Any]]) -> None:
        """Bulk upsert entity mentions across chunks using UNWIND."""
        if not items:
            return
        with self.driver.session(database=self.database) as session:
            session.run(
                """
                UNWIND $items AS item
                MATCH (c:Chunk {chunk_id: item.chunk_id})
                MERGE (e:Entity {entity_id: item.entity_id})
                SET e.case_id = $case_id,
                    e.type = item.entity_type,
                    e.value = item.value,
                    e.normalized = item.normalized,
                    e.confidence = item.confidence,
                    e.updated_at = datetime()
                MERGE (c)-[:MENTIONS]->(e)
                """,
                case_id=case_id,
                items=items,
            )

    def query_similar_chunks(self, case_id: str, embedding: list[float], k: int = 8) -> list[dict[str, Any]]:
        # Vector query runs across all indexed chunks. Over-fetch first, then filter
        # by case_id so low-k requests do not accidentally drop in-case matches.
        fetch_k = max(100, k * 25)
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                CALL db.index.vector.queryNodes($index_name, $fetch_k, $embedding)
                YIELD node, score
                WHERE node.case_id = $case_id
                RETURN node.chunk_id AS chunk_id,
                       node.doc_id AS doc_id,
                       node.text AS text,
                       score
                ORDER BY score DESC
                LIMIT $k
                """,
                index_name=self.vector_index_name,
                case_id=case_id,
                embedding=embedding,
                k=k,
                fetch_k=fetch_k,
            )
            return [dict(record) for record in result]

    def get_entity_neighbors(self, case_id: str, chunk_ids: list[str], limit: int = 20) -> list[dict[str, Any]]:
        if not chunk_ids:
            return []
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                UNWIND $chunk_ids AS cid
                MATCH (c:Chunk {chunk_id: cid, case_id: $case_id})-[:MENTIONS]->(e:Entity)
                RETURN e.value AS entity,
                       e.type AS type,
                       [] AS neighbors,
                       0 AS degree
                LIMIT $limit
                """,
                case_id=case_id,
                chunk_ids=chunk_ids,
                limit=limit,
            )
            return [dict(record) for record in result]

    # ------------------------------------------------------------------
    # Relationship discovery
    # ------------------------------------------------------------------

    def auto_link_related_entities(self, case_id: str) -> int:
        """Create RELATED_TO edges between entities sharing the same normalized value within a case."""
        max_group_size = int(os.getenv("AUTO_LINK_MAX_GROUP_SIZE", "20"))
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                MATCH (e:Entity {case_id: $case_id})
                WHERE e.normalized IS NOT NULL AND size(trim(e.normalized)) > 0
                WITH e.normalized AS normalized, collect(e) AS entities, count(*) AS freq
                WHERE freq >= 2 AND freq <= $max_group_size
                UNWIND range(0, size(entities) - 2) AS i
                UNWIND range(i + 1, size(entities) - 1) AS j
                WITH entities[i] AS e1, entities[j] AS e2
                WHERE NOT (e1)-[:RELATED_TO]-(e2)
                MERGE (e1)-[r:RELATED_TO {reason: 'same_normalized_value'}]->(e2)
                RETURN count(r) AS links_created
                """,
                case_id=case_id,
                max_group_size=max_group_size,
            )
            record = result.single()
            return record["links_created"] if record else 0

    def find_entity_connections(self, case_id: str, entity_value: str, limit: int = 30) -> list[dict[str, Any]]:
        """Find all entities connected to a given entity value (via shared chunks or RELATED_TO)."""
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                MATCH (e:Entity {case_id: $case_id})
                WHERE toLower(e.value) CONTAINS toLower($entity_value)
                OPTIONAL MATCH (e)<-[:MENTIONS]-(c:Chunk)-[:MENTIONS]->(e2:Entity)
                WHERE e2 <> e
                WITH e, collect(DISTINCT {entity: e2.value, type: e2.type, via: 'co_occurrence'}) AS co
                OPTIONAL MATCH (e)-[:RELATED_TO]-(e3:Entity)
                WITH e, co, collect(DISTINCT {entity: e3.value, type: e3.type, via: 'related_to'}) AS rel
                RETURN e.value AS source_entity,
                       e.type AS source_type,
                       co + rel AS connections
                LIMIT $limit
                """,
                case_id=case_id,
                entity_value=entity_value,
                limit=limit,
            )
            rows = []
            for record in result:
                rows.append({
                    "source_entity": record["source_entity"],
                    "source_type": record["source_type"],
                    "connections": record["connections"],
                })
            return rows

    def get_all_entity_relationships(self, case_id: str, limit: int = 50) -> list[dict[str, Any]]:
        """Get all entity co-occurrence relationships within a case."""
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                MATCH (e1:Entity {case_id: $case_id})<-[:MENTIONS]-(c:Chunk)-[:MENTIONS]->(e2:Entity {case_id: $case_id})
                WHERE elementId(e1) < elementId(e2)
                WITH e1, e2, count(c) AS shared_chunks
                RETURN e1.value AS entity1, e1.type AS type1,
                       e2.value AS entity2, e2.type AS type2,
                       shared_chunks
                ORDER BY shared_chunks DESC
                LIMIT $limit
                """,
                case_id=case_id,
                limit=limit,
            )
            return [dict(record) for record in result]

    def get_entity_summary(self, case_id: str, limit: int = 30) -> list[dict[str, Any]]:
        """Get a summary of all entities in a case with mention counts."""
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                MATCH (e:Entity {case_id: $case_id})<-[:MENTIONS]-(c:Chunk)
                WITH e, count(c) AS mention_count
                RETURN e.value AS entity, e.type AS type, mention_count
                ORDER BY mention_count DESC
                LIMIT $limit
                """,
                case_id=case_id,
                limit=limit,
            )
            return [dict(record) for record in result]

    def get_case_stats(self, case_id: str) -> dict[str, Any]:
        """Get statistics for a case: document, chunk, entity counts."""
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                MATCH (c:Case {case_id: $case_id})
                OPTIONAL MATCH (c)-[:HAS_DOCUMENT]->(d:Document)
                WITH c, count(d) AS doc_count, collect(d) AS docs
                UNWIND CASE WHEN size(docs) > 0 THEN docs ELSE [null] END AS d2
                OPTIONAL MATCH (d2)-[:HAS_CHUNK]->(ch:Chunk)
                WITH c, doc_count, count(ch) AS chunk_count
                OPTIONAL MATCH (ch2:Chunk {case_id: $case_id})-[:MENTIONS]->(e:Entity)
                WITH c, doc_count, chunk_count, count(DISTINCT e) AS entity_count
                RETURN doc_count, chunk_count, entity_count
                """,
                case_id=case_id,
            )
            record = result.single()
            if not record:
                return {"documents": 0, "chunks": 0, "entities": 0}
            return {
                "documents": record["doc_count"],
                "chunks": record["chunk_count"],
                "entities": record["entity_count"],
            }

    def get_graph_data(self, case_id: str, limit: int = 350) -> dict[str, Any]:
        """Get full graph data for visualization."""
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                MATCH (c:Case {case_id: $case_id})-[:HAS_DOCUMENT]->(d:Document)
                OPTIONAL MATCH (d)-[:HAS_CHUNK]->(ch:Chunk)
                OPTIONAL MATCH (ch)-[:MENTIONS]->(e:Entity)
                RETURN d.doc_id AS doc_id, d.filename AS filename, d.source AS source,
                       ch.chunk_id AS chunk_id,
                       e.entity_id AS entity_id, e.value AS entity_value, e.type AS entity_type
                LIMIT $limit
                """,
                case_id=case_id,
                limit=limit,
            )
            nodes: dict[str, dict] = {}
            edges: list[dict] = []
            for record in result:
                doc_id = record.get("doc_id")
                chunk_id = record.get("chunk_id")
                entity_id = record.get("entity_id")

                if doc_id and doc_id not in nodes:
                    nodes[doc_id] = {
                        "id": doc_id,
                        "label": record.get("filename") or doc_id,
                        "type": "document",
                        "source": record.get("source"),
                    }
                if chunk_id and chunk_id not in nodes:
                    nodes[chunk_id] = {
                        "id": chunk_id,
                        "label": f"chunk_{chunk_id[-6:]}",
                        "type": "chunk",
                    }
                if entity_id and entity_id not in nodes:
                    nodes[entity_id] = {
                        "id": entity_id,
                        "label": record.get("entity_value") or entity_id,
                        "type": record.get("entity_type") or "entity",
                    }
                if doc_id and chunk_id:
                    edges.append({"source": doc_id, "target": chunk_id, "type": "HAS_CHUNK"})
                if chunk_id and entity_id:
                    edges.append({"source": chunk_id, "target": entity_id, "type": "MENTIONS"})

            return {"nodes": list(nodes.values()), "edges": edges}

    def clear_case(self, case_id: str) -> dict[str, int]:
        """Delete all data for a case."""
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                MATCH (c:Case {case_id: $case_id})
                OPTIONAL MATCH (c)-[*]->(n)
                DETACH DELETE c, n
                RETURN count(n) AS deleted_nodes
                """,
                case_id=case_id,
            )
            record = result.single()
            return {"deleted_nodes": record["deleted_nodes"] if record else 0}

    def check_corpus_exists(self, case_id: str, topic: str = "") -> dict[str, Any]:
        """Check if a case already has a corpus built for the given topic.

        Returns dict with has_corpus bool, doc_count, chunk_count, and stored topic.
        """
        with self.driver.session(database=self.database) as session:
            result = session.run(
                """
                OPTIONAL MATCH (c:Case {case_id: $case_id})
                OPTIONAL MATCH (c)-[:HAS_DOCUMENT]->(d:Document)
                OPTIONAL MATCH (d)-[:HAS_CHUNK]->(ch:Chunk)
                RETURN c.topic AS stored_topic,
                       count(DISTINCT d) AS doc_count,
                       count(DISTINCT ch) AS chunk_count
                """,
                case_id=case_id,
            )
            record = result.single()
            if not record or record["doc_count"] == 0:
                return {"has_corpus": False, "doc_count": 0, "chunk_count": 0, "stored_topic": None}

            stored_topic = record["stored_topic"] or ""
            # Topic matches if the stored topic is a substring match (case-insensitive)
            topic_matches = (
                not topic
                or not stored_topic
                or topic.strip().lower() in stored_topic.lower()
                or stored_topic.lower() in topic.strip().lower()
            )
            return {
                "has_corpus": topic_matches and record["doc_count"] > 0 and record["chunk_count"] > 0,
                "doc_count": record["doc_count"],
                "chunk_count": record["chunk_count"],
                "stored_topic": stored_topic,
                "topic_matches": topic_matches,
            }


# ---------------------------------------------------------------------------
# Module-level singleton — Neo4j driver is thread-safe; reuse it.
# ---------------------------------------------------------------------------

_STORE_INSTANCE: Neo4jStore | None = None
_STORE_LOCK = threading.Lock()


def get_neo4j_store() -> Neo4jStore:
    """Return a long-lived shared Neo4jStore instance.

    The underlying Neo4j driver is thread-safe. Sessions are created
    per-call inside each method, so this is safe for concurrent use.
    Do NOT call .close() on the returned instance.
    """
    global _STORE_INSTANCE
    if _STORE_INSTANCE is not None:
        return _STORE_INSTANCE
    with _STORE_LOCK:
        if _STORE_INSTANCE is None:
            _STORE_INSTANCE = Neo4jStore()
        return _STORE_INSTANCE
