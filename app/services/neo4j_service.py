from contextlib import contextmanager
from typing import Iterator

from neo4j import GraphDatabase

from app.config import settings


class Neo4jService:
    def __init__(self) -> None:
        self.driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )

    def close(self) -> None:
        self.driver.close()

    def verify(self) -> bool:
        try:
            self.driver.verify_connectivity()
            return True
        except Exception:
            return False

    def run(self, query: str, parameters: dict | None = None) -> list[dict]:
        with self.driver.session(database=settings.neo4j_database) as session:
            return [dict(record) for record in session.run(query, parameters or {})]

    def execute_write(self, query: str, parameters: dict | None = None) -> None:
        with self.driver.session(database=settings.neo4j_database) as session:
            session.execute_write(
                lambda tx: tx.run(query, parameters or {}).consume()
            )
