"""Regression tests for GeminiMultimodalProvider schema generation, placeholder key guard, and tier routing."""

from __future__ import annotations

from typing import Any

import pytest
from google.genai import types

from app.core.config import settings
from app.domain.value_objects import ModelTier
from app.providers.llm.factory import LLMProviderPool
from app.providers.llm.gemini_provider import GeminiMultimodalProvider
from app.schemas.schemas import (
    ComprehensionDocument,
    ExecutionPlan,
    MathVisualOutput,
    RelatedWorksGapsOutput,
    UnifiedAnalysisOutput,
)


def _has_schema_keyword(node: Any, target_key: str, *, in_key_map: bool = False) -> bool:
    if isinstance(node, list):
        return any(_has_schema_keyword(item, target_key) for item in node)
    if not isinstance(node, dict):
        return False
    for key, value in node.items():
        if not in_key_map and key == target_key:
            return True
        if not in_key_map and key in ("properties", "$defs") and isinstance(value, dict):
            if _has_schema_keyword(value, target_key, in_key_map=True):
                return True
        elif _has_schema_keyword(value, target_key, in_key_map=False):
            return True
    return False


@pytest.mark.parametrize(
    "schema_cls",
    [
        ComprehensionDocument,
        MathVisualOutput,
        RelatedWorksGapsOutput,
        ExecutionPlan,
        UnifiedAnalysisOutput,
    ],
)
def test_gemini_json_schema_strips_defaults_and_validates_config(schema_cls):
    schema = GeminiMultimodalProvider._build_gemini_json_schema(schema_cls)
    assert not _has_schema_keyword(schema, "default")

    if schema_cls is MathVisualOutput:
        vis_props = schema["$defs"]["VisualizationSpec"]["properties"]
        assert "nodes_and_edges" in vis_props
        assert "anyOf" in vis_props["nodes_and_edges"]

    cfg = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_json_schema=schema,
        thinking_config=types.ThinkingConfig(thinking_budget=0),
    )
    assert cfg.response_mime_type == "application/json"
    assert cfg.response_json_schema == schema
    assert cfg.response_schema is None


def test_gemini_build_config_low_token_thinking_off():
    provider = GeminiMultimodalProvider(model="gemini-2.5-flash-lite", api_key="mock_key")
    cfg = provider._build_config(
        system_prompt="System prompt",
        temperature=0.1,
        thinking_mode="off",
        response_model=ComprehensionDocument,
    )
    assert cfg.thinking_config is not None
    assert cfg.thinking_config.thinking_budget == 0
    assert cfg.response_mime_type == "application/json"
    assert cfg.response_json_schema is not None
    assert cfg.response_schema is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "placeholder_key",
    ["", "mock_key", "your_llm_api_key_here", "your_gemini_api_key_here"],
)
async def test_gemini_placeholder_keys_fallback_cleanly_to_mock(monkeypatch, placeholder_key: str):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    provider = GeminiMultimodalProvider(model="gemini-2.5-flash-lite", api_key=placeholder_key)
    assert provider._client is None

    res = await provider.generate_structured_with_usage(
        prompt="Summarize paper",
        response_model=ComprehensionDocument,
        thinking_mode="off",
    )
    assert isinstance(res.data, ComprehensionDocument)
    assert 1 <= len(res.data.sections) <= 8


def test_llm_provider_pool_resolves_low_token_gemini_tiers(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(settings, "LLM_MODEL", "gemini-2.5-flash-lite")
    monkeypatch.setattr(settings, "LLM_FAST_PROVIDER", "gemini")
    monkeypatch.setattr(settings, "LLM_FAST_MODEL", "gemini-2.5-flash-lite")
    monkeypatch.setattr(settings, "LLM_API_KEY", "your_gemini_api_key_here")
    monkeypatch.setattr(settings, "LLM_FAST_API_KEY", None)

    pool = LLMProviderPool()
    primary = pool.resolve_tier_config(ModelTier.PRIMARY)
    fast = pool.resolve_tier_config(ModelTier.FAST)

    assert primary == ("gemini", "gemini-2.5-flash-lite", "your_gemini_api_key_here")
    assert fast == ("gemini", "gemini-2.5-flash-lite", "your_gemini_api_key_here")
