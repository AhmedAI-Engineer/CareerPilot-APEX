from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
LOCAL_ENV = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[str(ROOT_ENV), str(LOCAL_ENV)],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_secret_key: str = "careerpilot-v6-apex-production-secret-key-2026"

    # Multi-LLM & Open-Source AI Router (Auto-Failover across 8 Providers)
    llm_provider: str = "auto"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    deepseek_api_key: str = ""
    deepseek_model: str = "deepseek-chat"
    xai_grok_api_key: str = ""
    xai_grok_model: str = "grok-2-latest"
    openrouter_api_key: str = ""
    openrouter_model: str = "meta-llama/llama-3.3-70b-instruct:free"
    huggingface_api_key: str = ""
    huggingface_model: str = "Qwen/Qwen2.5-72B-Instruct"
    cerebras_api_key: str = ""
    cerebras_model: str = "llama-3.3-70b"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    # Global Multi-Platform Job Aggregators (LinkedIn, Indeed, Glassdoor, Bayt, GulfTalent)
    jsearch_rapidapi_key: str = ""
    serpapi_key: str = ""
    jooble_api_key: str = ""
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    himalayas_api_key: str = ""
    findwork_api_key: str = ""

    # Expanded Public Keyless Direct Company ATS Career Boards (Global + US + EU + UAE/GCC)
    greenhouse_boards: str = (
        "careem,talabat,propertyfinder,stripe,airbnb,figma,databricks,cloudflare,"
        "gitlab,deel,anthropic,scaleai,vercel,coinbase,robinhood,hubspot,pinterest,duolingo"
    )
    lever_boards: str = "palantir,spotify,wealthsimple,kitopi,zoox,mistral,plaid,shieldai"
    ashby_boards: str = "linear,ramp,notion,openai,perplexity,elevenlabs,supabase,posthog,cohere,replit"
    workable_boards: str = "huggingface,airalo,tabby,tamara,sarwa,huspy,skroutz,workable"
    recruitee_boards: str = "hotjar,bunq,tellent,framer"
    smartrecruiters_boards: str = "Visa,BoschGroup,Adidas,IKEA,PublicisGroupe,Skechers1"

    job_cache_ttl_seconds: int = 1200
    rate_limit_per_minute: int = 240
    database_path: str = "data/careerpilot_v4.db"
    cors_origins: str = "http://localhost:5173,http://localhost:5174,http://localhost:5175,http://127.0.0.1:5173,http://127.0.0.1:5174"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def active_llm_mode(self) -> str:
        pref = self.llm_provider.lower().strip()
        mapping = [
            ("gemini", self.gemini_api_key, f"gemini ({self.gemini_model})"),
            ("groq", self.groq_api_key, f"groq ({self.groq_model})"),
            ("deepseek", self.deepseek_api_key, f"deepseek ({self.deepseek_model})"),
            ("grok", self.xai_grok_api_key, f"xai-grok ({self.xai_grok_model})"),
            ("openrouter", self.openrouter_api_key, f"openrouter ({self.openrouter_model})"),
            ("cerebras", self.cerebras_api_key, f"cerebras ({self.cerebras_model})"),
            ("huggingface", self.huggingface_api_key, f"huggingface ({self.huggingface_model})"),
        ]
        for name, key, label in mapping:
            if pref == name and key:
                return label
        if pref == "ollama":
            return f"ollama ({self.ollama_model})"
        if pref == "heuristic":
            return "heuristic (instant zero-cost)"
        for _, key, label in mapping:
            if key:
                return label
        return "heuristic (instant zero-cost)"


settings = Settings()
