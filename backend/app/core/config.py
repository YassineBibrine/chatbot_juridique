from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "Qanouni - Assistant Juridique"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = True


settings = Settings()
