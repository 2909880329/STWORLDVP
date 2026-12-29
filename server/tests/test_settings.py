from __future__ import annotations

import pytest

from taoistworld.config import ConfigError, Settings


def test_defaults_are_safe_local_development_values():
    settings = Settings.from_env({})
    assert settings.app_name == "taoistworld-api"
    assert settings.app_version == "0.1.0"
    assert settings.environment == "development"
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000
    assert settings.log_level == "INFO"
    assert settings.docs_enabled is True
    with pytest.raises(Exception):
        settings.port = 9999  # frozen config


def test_environment_overrides_are_validated_and_normalised():
    settings = Settings.from_env(
        {
            "TAOISTWORLD_ENV": " TEST ",
            "TAOISTWORLD_HOST": "127.0.0.1",
            "TAOISTWORLD_PORT": "18080",
            "TAOISTWORLD_LOG_LEVEL": "debug",
            "TAOISTWORLD_DOCS_ENABLED": "off",
            "UNRELATED_VALUE": "ignored",
        }
    )
    assert settings.environment == "test"
    assert settings.port == 18080
    assert settings.log_level == "DEBUG"
    assert settings.docs_enabled is False


@pytest.mark.parametrize("raw", ["true", "TRUE", "1", "yes", "on"])
def test_truthy_boolean_values(raw):
    assert Settings.from_env({"TAOISTWORLD_DOCS_ENABLED": raw}).docs_enabled is True


@pytest.mark.parametrize("raw", ["false", "0", "no", "off"])
def test_falsy_boolean_values(raw):
    assert Settings.from_env({"TAOISTWORLD_DOCS_ENABLED": raw}).docs_enabled is False


@pytest.mark.parametrize(
    ("environ", "code"),
    [
        ({"TAOISTWORLD_ENV": "staging"}, "INVALID_ENVIRONMENT"),
        ({"TAOISTWORLD_HOST": "  "}, "INVALID_HOST"),
        ({"TAOISTWORLD_PORT": "abc"}, "INVALID_PORT"),
        ({"TAOISTWORLD_PORT": "0"}, "INVALID_PORT"),
        ({"TAOISTWORLD_PORT": "65536"}, "INVALID_PORT"),
        ({"TAOISTWORLD_LOG_LEVEL": "verbose"}, "INVALID_LOG_LEVEL"),
        ({"TAOISTWORLD_DOCS_ENABLED": "maybe"}, "INVALID_BOOLEAN"),
        ({"TAOISTWORLD_PORTT": "8000"}, "UNKNOWN_CONFIG_KEY"),
    ],
)
def test_bad_configuration_fails_fast(environ, code):
    with pytest.raises(ConfigError) as caught:
        Settings.from_env(environ)
    assert caught.value.code == code
