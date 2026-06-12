"""
Neo4j Knowledge Graph client for capability storage and retrieval.

Schema used:
  (:Capability {name, level, description, industry})
  (:Capability)-[:isParentOf]->(:Capability)
"""
import csv, io
from config import Config


class KGClient:
    def __init__(self):
        from neo4j import GraphDatabase
        self._driver = GraphDatabase.driver(
            Config.NEO4J_URI,
            auth=(Config.NEO4J_USER, Config.NEO4J_PASSWORD),
        )

    def close(self):
        self._driver.close()

    def fetch_capabilities(self, industry: str) -> str:
        """Return all capabilities for an industry as CSV (Level,Capability,Parent,Description)."""
        with self._driver.session() as session:
            result = session.run(
                """
                MATCH (c:Capability {industry: $industry})
                OPTIONAL MATCH (parent:Capability)-[:isParentOf]->(c)
                RETURN c.name        AS name,
                       c.level       AS level,
                       c.description AS description,
                       parent.name   AS parent
                ORDER BY c.level, c.name
                """,
                industry=industry,
            )
            rows = [
                {
                    "Level":       r["level"],
                    "Capability":  r["name"],
                    "Parent":      r["parent"] or "",
                    "Description": r["description"] or "",
                }
                for r in result
            ]

        if not rows:
            return ""

        buf = io.StringIO()
        w   = csv.DictWriter(buf, fieldnames=["Level", "Capability", "Parent", "Description"])
        w.writeheader()
        w.writerows(rows)
        return buf.getvalue()

    def save_capabilities(self, csv_text: str, industry: str) -> dict:
        """
        Upsert capabilities from CSV into the KG.
        Creates (:Capability) nodes and (:Capability)-[:isParentOf]->(:Capability) edges.
        Returns {"saved": <node count>, "relationships": <rel count>}.
        """
        reader = csv.DictReader(io.StringIO(csv_text.strip()))
        rows   = list(reader)

        nodes = rels = 0
        with self._driver.session() as session:
            # Pass 1 — upsert nodes
            for row in rows:
                name = (row.get("Capability") or "").strip()
                if not name:
                    continue
                session.run(
                    """
                    MERGE (c:Capability {name: $name, industry: $industry})
                    SET c.level       = $level,
                        c.description = $description
                    """,
                    name=name,
                    industry=industry,
                    level=int(row.get("Level") or 1),
                    description=(row.get("Description") or "").strip(),
                )
                nodes += 1

            # Pass 2 — upsert isParentOf edges
            for row in rows:
                parent = (row.get("Parent") or "").strip()
                child  = (row.get("Capability") or "").strip()
                if parent and child:
                    session.run(
                        """
                        MATCH (p:Capability {name: $parent, industry: $industry})
                        MATCH (c:Capability {name: $child,  industry: $industry})
                        MERGE (p)-[:isParentOf]->(c)
                        """,
                        parent=parent,
                        child=child,
                        industry=industry,
                    )
                    rels += 1

        return {"saved": nodes, "relationships": rels}


# Lazy singleton — instantiated only when Neo4j config is present
_client = None

def get_kg_client() -> KGClient:
    global _client
    if _client is None:
        _client = KGClient()
    return _client
