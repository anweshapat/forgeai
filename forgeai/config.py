"""Central configuration and budget settings for ForgeAI."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass
class BudgetConfig:
    """Stretch Goal 2: Token & latency budget per run with ROI early stopping."""
    max_tokens_per_run: int = int(os.getenv("FORGE_MAX_TOKENS_PER_RUN", "120000"))
    max_latency_seconds: float = float(os.getenv("FORGE_MAX_LATENCY_SECONDS", "180.0"))
    min_score_delta: float = float(os.getenv("FORGE_MIN_SCORE_DELTA", "0.02"))
    max_iterations: int = 3
    target_pass_rate: float = 0.88


@dataclass
class ForgeConfig:
    """Unified runtime configuration for ForgeAI."""
    groq_api_key: str = field(default_factory=lambda: os.getenv("GROQ_API_KEY", ""))
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    openai_base_url: str = field(default_factory=lambda: os.getenv("OPENAI_BASE_URL", ""))
    ollama_base_url: str = field(default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    primary_model: str = field(default_factory=lambda: os.getenv("FORGE_MODEL", "llama-3.1-8b-instant"))
    judge_model: str = field(default_factory=lambda: os.getenv("FORGE_JUDGE_MODEL", "llama-3.1-8b-instant"))
    ollama_model: str = field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "llama3.2:3b"))
    budget: BudgetConfig = field(default_factory=BudgetConfig)
    prompts_dir: Path = PROJECT_ROOT / "prompts"
    artifacts_dir: Path = PROJECT_ROOT / "artifacts"
    data_dir: Path = PROJECT_ROOT / "data"
