from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    basic_auth_username: str = "admin"
    basic_auth_password: str = "secret"

    class Config:
        env_file = ".env"


settings = Settings()
