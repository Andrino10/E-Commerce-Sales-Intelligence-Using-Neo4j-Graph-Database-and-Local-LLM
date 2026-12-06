from app.services.neo4j_service import Neo4jService


class GraphAnalytics:
    def __init__(self, neo4j: Neo4jService) -> None:
        self.neo4j = neo4j

    def status(self) -> dict:
        try:
            available = self.neo4j.run(
                "RETURN gds.version() AS version"
            ) if False else []
            return {"installed": bool(available), "note": "GDS akan dipetakan setelah impor"}
        except Exception:
            return {"installed": False, "note": "GDS belum tersedia atau belum diuji"}
