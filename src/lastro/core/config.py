"""Application settings, read from the environment (plan NUC-01, D3 and D7).

Reading the settings never opens a connection. Every module that needs a setting calls
`get_settings()`; nothing here keeps mutable global state.
"""

from pydantic import Field, IPvAnyNetwork, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings of the API and of the migrations.

    Attributes:
        database_url: SQLAlchemy URL used by the API, as the application role
            (`DATABASE_URL`).
        migrations_database_url: SQLAlchemy URL used only by Alembic, as the owner role
            (`MIGRATIONS_DATABASE_URL`). Optional for the API process.
        invitation_hours: how long an accountant invitation is valid, in hours
            (`LASTRO_CONVITE_HORAS`, default 48, at least 1; ACE-02, plan D3).
        link_days: how long a client link is valid, in days (`LASTRO_LINK_DIAS`, default 7,
            at least 1; D-06, `DECISIONS.md` ACE-05/Q2).
        link_attempts: refused links of one IP in 15 minutes that pause it on the public route
            (`LASTRO_LINK_TENTATIVAS`, default 20, at least 1; ACE-05, plan D11).
        hosted_api: require a shared counter and explicit trusted proxy networks.
        link_counter_key: shared HMAC key; selects the PostgreSQL refusal counter
            (`LASTRO_LINK_COUNTER_KEY`).
        trusted_link_proxies: immediate peer networks allowed to supply Fly-Client-IP
            (`LASTRO_TRUSTED_LINK_PROXIES`, JSON array of CIDRs).
        upload_max_mb: largest accepted statement in MiB (`LASTRO_ENVIO_MB`, default 20,
            from 1 to 20; ENV-01).
        llm_base_url: base URL of an OpenAI-compatible AI API (`LASTRO_LLM_BASE_URL`; IA-05).
        llm_model: model name, as shown in the provider's panel (`LASTRO_LLM_MODEL`; IA-05).
        llm_api_key: key of the AI API (`LASTRO_LLM_API_KEY`; IA-05). Never shown in `repr()`.
            Without key, URL or model the AI is off (`ai.service.build_llm_client`).
        llm_timeout: seconds to wait for one AI call (`LASTRO_LLM_TIMEOUT`, default 15, from 1
            to 120; IA-05). Out of range stops the API from starting.
        llm_cache_dir: folder of the AI answer cache (`LASTRO_LLM_CACHE_DIR`; IA-05, plan D6).
            Absent or blank: no cache.
    """

    model_config = SettingsConfigDict(
        extra="ignore", frozen=True, populate_by_name=True
    )

    # repr=False: the URLs carry passwords and must not show up in logs or tracebacks.
    database_url: str = Field(repr=False)
    migrations_database_url: str | None = Field(default=None, repr=False)
    invitation_hours: int = Field(
        default=48, ge=1, validation_alias="LASTRO_CONVITE_HORAS"
    )
    link_days: int = Field(default=7, ge=1, validation_alias="LASTRO_LINK_DIAS")
    link_attempts: int = Field(
        default=20, ge=1, validation_alias="LASTRO_LINK_TENTATIVAS"
    )
    hosted_api: bool = Field(default=False, validation_alias="LASTRO_HOSTED_API")
    link_counter_key: SecretStr | None = Field(
        default=None, min_length=32, validation_alias="LASTRO_LINK_COUNTER_KEY", repr=False
    )
    trusted_link_proxies: tuple[IPvAnyNetwork, ...] = Field(
        default=(), validation_alias="LASTRO_TRUSTED_LINK_PROXIES"
    )
    upload_max_mb: int = Field(
        default=20, ge=1, le=20, validation_alias="LASTRO_ENVIO_MB"
    )
    # IA-05: the AI provider. A blank value counts as absent (plan D5).
    llm_base_url: str | None = Field(
        default=None, validation_alias="LASTRO_LLM_BASE_URL"
    )
    llm_model: str | None = Field(default=None, validation_alias="LASTRO_LLM_MODEL")
    llm_api_key: SecretStr | None = Field(
        default=None, repr=False, validation_alias="LASTRO_LLM_API_KEY"
    )
    llm_timeout: int = Field(
        default=15, ge=1, le=120, validation_alias="LASTRO_LLM_TIMEOUT"
    )
    llm_cache_dir: str | None = Field(
        default=None, validation_alias="LASTRO_LLM_CACHE_DIR"
    )


def get_settings() -> Settings:
    """Read the settings from the current environment.

    Returns:
        A new `Settings` built from the environment variables.

    Raises:
        pydantic.ValidationError: if `DATABASE_URL` is missing.
    """
    return Settings()
