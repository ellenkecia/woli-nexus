from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    db_server:             str  = "localhost"
    db_name:               str  = "WoliNexus"
    db_user:               str  = ""
    db_password:           str  = ""
    db_trusted_connection: bool = True   # Windows Auth (local); False = usuário/senha (Porta80)

    # Google Custom Search API (gratuito: 100 buscas/dia)
    # Setup: console.cloud.google.com → Custom Search JSON API → API Key
    #        cse.google.com → novo Search Engine → "Pesquisar na web inteira" → CX ID
    google_api_key:    str = ""
    google_cx:         str = ""
    brave_api_key:     str = ""

    # Análise IA — usa o primeiro provider configurado
    # OpenAI (pago, melhor): platform.openai.com → API Keys
    # Groq (grátis):         console.groq.com → API Keys → Create
    # Gemini (grátis):       aistudio.google.com → Get API key
    # Claude (pago):         console.anthropic.com → API Keys → Create Key
    openai_api_key:    str = ""
    groq_api_key:      str = ""
    gemini_api_key:    str = ""
    anthropic_api_key: str = ""

    # Prospecção por critério — Receita Federal via Brasil.io
    # Setup: brasil.io → Conta → Tokens → Gerar token
    brasil_io_token: str = ""

    odbc_driver: str = "ODBC Driver 17 for SQL Server"
    environment: str = "local"
    api_host:    str = "0.0.0.0"
    api_port:    int = 8000

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
