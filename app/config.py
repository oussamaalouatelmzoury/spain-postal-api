from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://postal:postal@localhost:5433/postal"


settings = Settings()
