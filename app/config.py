from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # WhatsApp Cloud API
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_verify_token: str = "studybot_verify_secret"

    # Gemini
    gemini_api_key: str = ""

    # Razorpay
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_payment_link: str = "https://rzp.io/l/studybot-pro"

    # App config
    free_question_limit: int = 10
    chroma_db_path: str = "./chroma_data"
    database_path: str = "./studybot.db"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
