"""Environment and project settings."""

from dataclasses import dataclass


@dataclass
class Settings:
    """Application settings loaded from environment."""

    app_name: str = "retail-inventory-agent"
