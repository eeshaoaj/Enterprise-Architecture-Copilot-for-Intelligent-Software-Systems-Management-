import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Azure OpenAI
    AZURE_ENDPOINT: str = os.getenv("AZURE_ENDPOINT", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    MODEL_NAME: str     = os.getenv("MODEL_NAME", "gpt-5.4-1")

    # Flask
    FLASK_SECRET_KEY: str = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")
    FLASK_HOST: str       = os.getenv("FLASK_HOST", "0.0.0.0")
    FLASK_PORT: int       = int(os.getenv("FLASK_PORT", "5000"))
    FLASK_DEBUG: bool     = os.getenv("FLASK_DEBUG", "True").lower() == "true"

    # Neo4j Knowledge Graph
    NEO4J_URI:      str = os.getenv("NEO4J_URI",      "bolt://localhost:7687")
    NEO4J_USER:     str = os.getenv("NEO4J_USER",     "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "")

    @classmethod
    def validate(cls):
        if not cls.OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY is required. "
                "Rename .env.example → .env and add your key."
            )


Config.validate()
