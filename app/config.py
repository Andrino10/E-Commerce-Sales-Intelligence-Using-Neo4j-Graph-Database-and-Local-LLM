import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    neo4j_uri: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user: str = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password: str = os.getenv("NEO4J_PASSWORD", "")
    neo4j_database: str = os.getenv("NEO4J_DATABASE", "neo4j")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen3.5:0.8b")
    ollama_url: str = os.getenv("OLLAMA_URL", "http://localhost:11434")


settings = Settings()
