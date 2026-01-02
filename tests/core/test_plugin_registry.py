"""Tests for plugin registry."""

from pathlib import Path

import pytest

from core.plugins.base import PluginBase
from core.plugins.models import PluginMeta
from core.plugins.registry import PluginRegistry
from pydantic import BaseModel


class DummyConfig(BaseModel):
    """Dummy config for test plugin."""
    test_field: str = "default"


class DummyPlugin(PluginBase):
    """Test plugin implementation."""

    def meta(self) -> PluginMeta:
        return PluginMeta(
            plugin_id="dummy",
            name="Dummy Plugin",
            version="1.0.0",
        )

    def config_model(self) -> type[BaseModel]:
        return DummyConfig

    def capabilities(self) -> list[str]:
        return ["test.capability"]

    async def validate_config(self, cfg: BaseModel, core, instance_id: str) -> None:
        pass


def test_registry_creation():
    """Test creating a plugin registry."""
    registry = PluginRegistry()
    assert registry is not None
    assert registry.list_plugins() == {}


def test_register_plugin_manually():
    """Test manually registering a plugin."""
    registry = PluginRegistry()
    registry._plugins["dummy"] = DummyPlugin
    
    plugins = registry.list_plugins()
    assert "dummy" in plugins
    assert plugins["dummy"] is DummyPlugin


def test_get_plugin():
    """Test retrieving a plugin by ID."""
    registry = PluginRegistry()
    registry._plugins["dummy"] = DummyPlugin
    
    plugin_class = registry.get_plugin("dummy")
    assert plugin_class is DummyPlugin


def test_get_nonexistent_plugin():
    """Test retrieving non-existent plugin returns None."""
    registry = PluginRegistry()
    plugin_class = registry.get_plugin("nonexistent")
    assert plugin_class is None


def test_discover_plugins_empty_dir(tmp_path):
    """Test discovering plugins from empty directory."""
    registry = PluginRegistry()
    registry.discover_plugins(drop_in_dir=tmp_path)
    
    assert registry.list_plugins() == {}
