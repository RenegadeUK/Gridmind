"""Base class for all Gridmind plugins."""

from abc import ABC, abstractmethod
from typing import Any, Optional

from pydantic import BaseModel

from .models import (
    ActionDescriptor,
    ActionResult,
    Entity,
    EntityState,
    JobQueued,
    PluginMeta,
    PriceInterval,
    WebhookResponse,
)


class PluginBase(ABC):
    """Abstract base class for Gridmind plugins.
    
    ALL methods below that interact with external systems are async.
    Core calls them with `await` and enforces timeouts.
    """

    @abstractmethod
    def meta(self) -> PluginMeta:
        """Return plugin metadata.
        
        Must be synchronous and lightweight (no I/O).
        """
        pass

    @abstractmethod
    def config_model(self) -> type[BaseModel]:
        """Return Pydantic model for plugin configuration.
        
        Used to auto-generate UI forms.
        """
        pass

    @abstractmethod
    def capabilities(self) -> list[str]:
        """Return list of capabilities this plugin provides.
        
        Examples:
        - pricing.import
        - devices.switch
        - devices.meter
        - ev.charge_control
        - actions
        """
        pass

    @abstractmethod
    async def validate_config(
        self, cfg: BaseModel, core: Any, instance_id: str
    ) -> None:
        """Validate plugin configuration.
        
        Called:
        1. On UI 'Save' (must fail fast)
        2. On application startup for each enabled instance
        3. On explicit 'Test connection' in UI
        
        Raise PluginConfigError or PluginAuthError on failure.
        
        Args:
            cfg: Plugin-specific configuration (from config_model())
            core: Core API interface (secrets, jobs, scheduler)
            instance_id: UUID of this plugin instance
        """
        pass

    async def startup(self, core: Any) -> None:
        """Called once when plugin is loaded at application startup.
        
        Optional. Use for one-time initialization.
        
        Args:
            core: Core API interface
        """
        pass

    async def shutdown(self) -> None:
        """Called once during application shutdown.
        
        Optional. Use for cleanup.
        """
        pass

    # Capability-specific methods (implement only if capability advertised)

    async def fetch_prices(
        self, cfg: BaseModel, start_utc: Any, end_utc: Any
    ) -> list[PriceInterval]:
        """Fetch electricity price data.
        
        Required if 'pricing.import' capability advertised.
        
        Args:
            cfg: Plugin configuration
            start_utc: Start of period (timezone-aware datetime)
            end_utc: End of period (timezone-aware datetime)
            
        Returns:
            List of normalized PriceInterval objects
        """
        raise NotImplementedError("fetch_prices() not implemented")

    async def list_entities(self, cfg: BaseModel) -> list[Entity]:
        """List all entities managed by this plugin.
        
        Required if any 'devices.*' capability advertised.
        
        Args:
            cfg: Plugin configuration
            
        Returns:
            List of normalized Entity objects
        """
        raise NotImplementedError("list_entities() not implemented")

    async def poll(self, cfg: BaseModel) -> list[EntityState]:
        """Poll current state of all entities.
        
        Required if any 'devices.*' capability advertised.
        
        Args:
            cfg: Plugin configuration
            
        Returns:
            List of EntityState updates
        """
        raise NotImplementedError("poll() not implemented")

    async def list_actions(self, cfg: BaseModel) -> list[ActionDescriptor]:
        """List available actions.
        
        Required if 'actions' capability advertised.
        
        Args:
            cfg: Plugin configuration
            
        Returns:
            List of ActionDescriptor objects
        """
        raise NotImplementedError("list_actions() not implemented")

    async def execute_action(
        self, cfg: BaseModel, action_id: str, params: dict[str, Any]
    ) -> ActionResult | JobQueued:
        """Execute an action.
        
        Required if 'actions' capability advertised.
        
        If operation completes within 5 seconds, return ActionResult.
        If operation may take longer, enqueue via core.jobs and return JobQueued.
        
        Args:
            cfg: Plugin configuration
            action_id: Action identifier
            params: Action parameters
            
        Returns:
            ActionResult (immediate) or JobQueued (background)
        """
        raise NotImplementedError("execute_action() not implemented")

    async def handle_webhook(
        self, request: Any, cfg: BaseModel, instance_id: str
    ) -> WebhookResponse:
        """Handle inbound webhook from provider.
        
        Optional. Implement if plugin needs to receive push notifications.
        
        Core routes POST /webhooks/{plugin_id}/{instance_id} to this method.
        
        Args:
            request: FastAPI Request object
            cfg: Plugin configuration
            instance_id: UUID of this plugin instance
            
        Returns:
            WebhookResponse
        """
        raise NotImplementedError("handle_webhook() not implemented")
