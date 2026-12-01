"""ParamHub provider for Hermes Agent.

ParamHub (https://paramhub.com) is a pay-per-token API for Kimi and GLM models. This plugin
registers ``paramhub`` as a provider, so ``hermes model``, ``--provider paramhub`` and
``hermes doctor`` work without editing config.yaml.

Install::

    hermes plugins install paramhub --enable
    hermes model            # pick "ParamHub", paste your key, pick a model

Requests go to ParamHub's OpenAI-compatible Chat Completions endpoint in Hermes's default request
shape. The one addition is the thinking level, on the models that take one.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from decimal import Decimal
from typing import Any

from providers import register_provider
from providers.base import ProviderProfile

BASE_URL = "https://api.paramhub.com/v1"
KEY_ENV = "PARAMHUB_API_KEY"
CONTEXT_WINDOW = 1_048_576
PRICING_URL = "https://paramhub.com/pricing"
PRICING_VERSION = "paramhub-2026-11-30"

# Hermes's effort ladder, weakest first.
_LADDER = ("minimal", "low", "medium", "high", "xhigh", "max", "ultra")


@dataclass(frozen=True)
class Model:
    """One ParamHub model. Prices are USD per 1M tokens, as listed on paramhub.com/pricing."""

    input: str
    cached_input: str
    output: str
    # reasoning_effort values the model takes, weakest first. Empty: it has no thinking control.
    efforts: tuple = ()
    # Hermes levels the model does not have, mapped to the level that stands in for them.
    # Any other missing level goes to the nearest weaker one, or to the weakest the model has.
    stand_ins: tuple = ()
    # False: thinking cannot be switched off, so "off" sends the weakest level instead.
    can_disable: bool = True


MODELS = {
    "kimi-k3.1-pro": Model("1.70", "0.17", "8.50", efforts=("low", "high", "max"),
                           stand_ins=(("medium", "high"), ("xhigh", "max"))),
    "GLM-5.2": Model("0.84", "0.16", "2.64", efforts=("high", "max"), stand_ins=(("xhigh", "max"),)),
    "GLM-5.3": Model("0.91", "0.17", "2.86", efforts=("low", "high", "max"),
                     stand_ins=(("medium", "high"), ("xhigh", "max")), can_disable=False),
    "candid": Model("0.15", "0.03", "0.60"),
}
_BY_LOWER = {name.lower(): (name, row) for name, row in MODELS.items()}


def lookup(model: str | None) -> Model | None:
    """The row for a model id, whatever its letter case; None for a model this plugin does not know."""
    found = _BY_LOWER.get((model or "").strip().lower())
    return found[1] if found else None


def wire_effort(row: Model, effort: str) -> str | None:
    """The reasoning_effort value to send for a Hermes effort level, or None to send none."""
    if not row.efforts or effort not in _LADDER:
        return None
    if effort in row.efforts:
        return effort
    stand_in = dict(row.stand_ins).get(effort)
    if stand_in:
        return stand_in
    weaker = [level for level in row.efforts if _LADDER.index(level) < _LADDER.index(effort)]
    return weaker[-1] if weaker else row.efforts[0]


def cost_label(amount: Decimal) -> str:
    if amount == 0:
        return "$0.00"
    if amount >= Decimal("0.01"):
        return f"~${amount:.2f}"
    return f"~${amount:.4f}" if amount >= Decimal("0.00005") else "~$<0.0001"


def setup_efforts(model: str) -> tuple | None:
    """Levels the `hermes setup` effort picker offers; None leaves an unknown model to Hermes."""
    row = lookup(model)
    return row.efforts if row else None


class ParamHubProfile(ProviderProfile):
    """ParamHub: per-model thinking levels, context size and list prices."""

    def build_api_kwargs_extras(
        self, *, reasoning_config: dict | None = None, model: str | None = None, **context: Any
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        row = lookup(model)
        # No choice made, or a model without thinking control: send nothing, the model's default applies.
        if row is None or not row.efforts or not isinstance(reasoning_config, dict):
            return {}, {}
        effort = str(reasoning_config.get("effort") or "").strip().lower()
        if reasoning_config.get("enabled") is False or effort == "none":
            if row.can_disable:
                return {"thinking": {"type": "disabled"}}, {}
            return {}, {"reasoning_effort": row.efforts[0]}
        sent = wire_effort(row, effort)
        return ({}, {"reasoning_effort": sent}) if sent else ({}, {})

    def get_model_context_length(self, model: str) -> int | None:
        return CONTEXT_WINDOW if lookup(model) else None

    def get_usage_cost(self, model: str, usage: Any) -> Any | None:
        """An estimate from the list prices. Cache writes are not charged."""
        row = lookup(model)
        if row is None:
            return None
        try:
            from agent.usage_pricing import CostResult

            amount = (
                Decimal(usage.input_tokens) * Decimal(row.input)
                + Decimal(usage.cache_read_tokens) * Decimal(row.cached_input)
                + Decimal(usage.output_tokens) * Decimal(row.output)
            ) / Decimal(1_000_000)
            return CostResult(
                amount_usd=amount, status="estimated", source="official_docs_snapshot",
                label=cost_label(amount), pricing_version=PRICING_VERSION,
            )
        except Exception:
            return None  # Hermes then shows the cost as unknown


def _profile() -> ParamHubProfile:
    options = dict(
        name="paramhub",
        display_name="ParamHub",
        description="ParamHub: Kimi and GLM models, pay per token",
        signup_url="https://paramhub.com/dashboard/keys",
        # The trailing *_BASE_URL entry is Hermes's hook for a user's own base URL.
        env_vars=(KEY_ENV, "PARAMHUB_BASE_URL"),
        base_url=BASE_URL,
        auth_type="api_key",
        # Shown when the live GET /v1/models fetch fails. The live list is the one your key can use.
        fallback_models=tuple(MODELS),
        model_capabilities={
            name: {
                "supports_reasoning": bool(row.efforts),
                "supports_vision": False,
                "supports_tools": True,
                "context_window": CONTEXT_WINDOW,
            }
            for name, row in MODELS.items()
        },
        setup_reasoning_efforts=setup_efforts,
    )
    # A Hermes release that does not define one of these options yet still loads the plugin.
    known = {f.name for f in fields(ProviderProfile)}
    return ParamHubProfile(**{key: value for key, value in options.items() if key in known})


paramhub = _profile()
register_provider(paramhub)
