from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    gemini_api_key: str = ""
    embedding_model: str = "gemini-embedding-001"
    generation_model: str = "gemini-3.5-flash-lite"
    chroma_persist_dir: str = "./data/chroma_db"
    collection_name: str = "smart_documents"
    chunk_size: int = 1000
    chunk_overlap: int = 200

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def validate_api_key(self) -> None:
        if not self.gemini_api_key or self.gemini_api_key == "your_gemini_api_key_here":
            raise ValueError(
                "GEMINI_API_KEY is missing. Open the .env file and paste your Gemini API key."
            )


settings = Settings()
