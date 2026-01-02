"""Normalized models for plugin data interchange."""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class PluginMeta(BaseModel):
    """Plugin metadata."""

    plugin_id: str = Field(..., description="Stable lowercase identifier (e.g., 'octopus')")
    name: str = Field(..., description="Human-readable name")
    version: str = Field(..., description="Semantic version")
    description: Optional[str] = None
    author: Optional[str] = None
    url: Optional[str] = None


class PriceInterval(BaseModel):
    """Normalized electricity pricing interval.
    
    Rules:
    - Never store floats for money (use minor units: pence, cents)
    - Never assume half-hourly intervals (support arbitrary durations)
    - Timestamps must be timezone-aware UTC
    """

    interval_start_utc: datetime = Field(..., description="Start of interval (UTC)")
    interval_end_utc: datetime = Field(..., description="End of interval (UTC)")
    price_minor: int = Field(..., description="Price in minor currency units (e.g., pence)")
    currency: str = Field(..., description="ISO 4217 currency code (e.g., 'GBP')")
    unit: Literal["kWh"] = Field(default="kWh", description="Unit of measurement")
    direction: Literal["import", "export"] = Field(
        default="import", description="Import or export"
    )
    region: Optional[str] = Field(None, description="Geographic region")
    tariff_code: Optional[str] = Field(None, description="Provider tariff code")
    meta: dict[str, Any] = Field(
        default_factory=dict, description="Provider-specific metadata (no secrets)"
    )


class Entity(BaseModel):
    """Normalized device entity.
    
    Represents any controllable or monitorable device (switch, meter, thermostat, EV, battery).
    """

    entity_id: str = Field(..., description="Unique ID: plugin_id:external_id")
    kind: str = Field(
        ..., description="Entity type (switch, meter, thermostat, ev, battery, etc.)"
    )
    name: str = Field(..., description="Human-readable name")
    capabilities: list[str] = Field(
        ..., description="Dot-namespaced capabilities (e.g., devices.switch.on)"
    )
    state: dict[str, Any] = Field(..., description="Current state values")
    updated_at_utc: datetime = Field(..., description="Last update timestamp (UTC)")
    meta: dict[str, Any] = Field(
        default_factory=dict, description="Provider-specific metadata (no secrets)"
    )


class EntityState(BaseModel):
    """Entity state update."""

    entity_id: str
    state: dict[str, Any]
    updated_at_utc: datetime


class ActionDescriptor(BaseModel):
    """Describes an executable action."""

    action_id: str = Field(..., description="Unique action identifier")
    name: str = Field(..., description="Human-readable name")
    description: Optional[str] = None
    parameters: dict[str, Any] = Field(
        default_factory=dict, description="JSON Schema for action parameters"
    )


class ActionResult(BaseModel):
    """Immediate action execution result."""

    success: bool
    message: Optional[str] = None
    data: dict[str, Any] = Field(default_factory=dict)


class JobQueued(BaseModel):
    """Long-running action queued for background execution."""

    job_id: str
    message: Optional[str] = "Job queued for execution"


class WebhookResponse(BaseModel):
    """Response from webhook handler."""

    status: Literal["ok", "error"] = "ok"
    message: Optional[str] = None


# Exception hierarchy
class PluginError(Exception):
    """Base exception for all plugin errors."""

    pass


class PluginConfigError(PluginError):
    """Invalid or missing configuration."""

    pass


class PluginAuthError(PluginError):
    """Authentication failed or expired."""

    pass


class PluginRateLimitError(PluginError):
    """Rate limit exceeded."""

    pass


class PluginAPIError(PluginError):
    """Upstream API failure."""

    pass


class PluginTemporaryError(PluginError):
    """Retryable network/timeout error."""

    pass


class PluginPermanentError(PluginError):
    """Non-retryable error."""

    pass
