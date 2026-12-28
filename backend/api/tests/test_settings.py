"""Settings tests."""

from backend.api.app.core.config import Settings


def test_settings_defaults_and_cors() -> None:
    settings = Settings(
        cors_origins="http://localhost:3000, http://127.0.0.1:3000",
        database_url="postgresql+psycopg://user:pass@localhost:5432/test",
    )
    assert settings.app_name == "WiseFlow"
    assert settings.cors_origin_list == [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


def test_settings_accept_cloud_service_configuration() -> None:
    settings = Settings(
        database_url="postgresql+psycopg://user:pass@neon.example/db?sslmode=require",
        database_url_unpooled="postgresql://migration:pass@neon.example/db?sslmode=require",
        redis_url="rediss://default:token@upstash.example:6379",
        qdrant_url="https://cluster.qdrant.example",
        qdrant_api_key="qdrant-token",
        s3_endpoint_url="https://s3.us-west-004.backblazeb2.com",
        s3_region="us-west-004",
        s3_bucket_name="documents",
        s3_access_key_id="r2-access-key",
        s3_secret_access_key="r2-secret-key",
        llm_provider="gemini",
        gemini_api_key="gemini-key",
        gemini_model="gemini-model",
    )

    assert settings.database_url.endswith("sslmode=require")
    assert settings.database_url_unpooled is not None
    assert settings.database_url_unpooled.startswith("postgresql://")
    assert settings.redis_url.startswith("rediss://")
    assert settings.qdrant_api_key == "qdrant-token"
    assert settings.s3_region == "us-west-004"
    assert settings.llm_provider == "gemini"
    assert settings.gemini_api_key == "gemini-key"
    assert settings.gemini_model == "gemini-model"
