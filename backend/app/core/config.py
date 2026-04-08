# from pydantic_settings import BaseSettings
# from typing import Optional


# class Settings(BaseSettings):
#     # Database
#     DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/abc_energy"
    
#     # OpenAI
#     OPENAI_API_KEY: str
    
#     # Application
#     APP_NAME: str = "ABC Energy Lead Qualifier"
#     VERSION: str = "1.0.0"
#     DEBUG: bool = False
    
#     # CORS
#     ALLOWED_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
#     # Logging
#     LOG_LEVEL: str = "INFO"
    
#     class Config:
#         env_file = ".env"


# settings = Settings()


# from pydantic_settings import BaseSettings
# from typing import List

# class Settings(BaseSettings):
#     # Database
#     DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/abc_energy"
    
#     # OpenAI
#     OPENAI_API_KEY: str
    
#     # Application
#     APP_NAME: str = "ABC Energy Lead Qualifier"
#     VERSION: str = "1.0.0"
#     DEBUG: bool = False
    
#     # CORS
#     ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
#     # Logging
#     LOG_LEVEL: str = "INFO"
    
#     class Config:
#         env_file = ".env"
#         env_file_encoding = "utf-8"

# settings = Settings()

# app/core/config.py
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/abc_energy"
    
    # OpenAI
    OPENAI_API_KEY: str  # required, read from .env
    
    # Application
    APP_NAME: str = "ABC Energy Lead Qualifier"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Create a global settings instance
settings = Settings()
print(settings.OPENAI_API_KEY)