"""Plugin discovery and registration."""

import importlib
import logging
import sys
from pathlib import Path
from typing import Type

from .base import PluginBase

logger = logging.getLogger(__name__)


class PluginRegistry:
    """Discovers and manages plugin instances."""

    def __init__(self) -> None:
        self._plugins: dict[str, Type[PluginBase]] = {}

    def discover_plugins(self, drop_in_dir: Path | None = None) -> None:
        """Discover plugins from entry points and drop-in directory.
        
        Args:
            drop_in_dir: Path to /config/plugins/local (optional)
        """
        # 1. Discover from entry points
        self._discover_entry_points()

        # 2. Discover from drop-in directory
        if drop_in_dir and drop_in_dir.exists():
            self._discover_drop_in(drop_in_dir)

        logger.info(
            "Plugin discovery complete",
            extra={"plugin_count": len(self._plugins), "plugins": list(self._plugins.keys())},
        )

    def _discover_entry_points(self) -> None:
        """Discover plugins from Python entry points."""
        try:
            # Python 3.10+ uses importlib.metadata
            from importlib.metadata import entry_points
        except ImportError:
            # Fallback for Python 3.9
            from importlib_metadata import entry_points  # type: ignore

        # Load plugins from gridmind.plugins entry point group
        eps = entry_points()
        plugin_eps = eps.select(group="gridmind.plugins") if hasattr(eps, "select") else eps.get("gridmind.plugins", [])  # type: ignore

        for ep in plugin_eps:
            try:
                plugin_class = ep.load()
                if not issubclass(plugin_class, PluginBase):
                    logger.warning(
                        "Entry point does not inherit from PluginBase",
                        extra={"entry_point": ep.name, "class": plugin_class},
                    )
                    continue

                # Instantiate plugin to get metadata
                plugin = plugin_class()
                meta = plugin.meta()
                
                if meta.plugin_id in self._plugins:
                    logger.warning(
                        "Duplicate plugin_id found, skipping",
                        extra={"plugin_id": meta.plugin_id, "source": "entry_point"},
                    )
                    continue

                self._plugins[meta.plugin_id] = plugin_class
                logger.info(
                    "Discovered plugin from entry point",
                    extra={
                        "plugin_id": meta.plugin_id,
                        "name": meta.name,
                        "version": meta.version,
                    },
                )
            except Exception as e:
                logger.error(
                    "Failed to load plugin from entry point",
                    extra={"entry_point": ep.name, "error": str(e)},
                    exc_info=True,
                )

    def _discover_drop_in(self, drop_in_dir: Path) -> None:
        """Discover plugins from drop-in directory.
        
        Args:
            drop_in_dir: Path to /config/plugins/local
        """
        if not drop_in_dir.is_dir():
            return

        # Add drop-in directory to Python path
        drop_in_str = str(drop_in_dir)
        if drop_in_str not in sys.path:
            sys.path.insert(0, drop_in_str)

        # Scan for Python packages
        for item in drop_in_dir.iterdir():
            if not item.is_dir() or item.name.startswith("_"):
                continue

            # Check if it's a Python package
            init_file = item / "__init__.py"
            if not init_file.exists():
                continue

            try:
                # Import the package
                module = importlib.import_module(item.name)

                # Look for PluginBase subclasses in module
                plugin_class = None
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if (
                        isinstance(attr, type)
                        and issubclass(attr, PluginBase)
                        and attr is not PluginBase
                    ):
                        plugin_class = attr
                        break

                if not plugin_class:
                    logger.warning(
                        "No PluginBase subclass found in package",
                        extra={"package": item.name},
                    )
                    continue

                # Instantiate plugin to get metadata
                plugin = plugin_class()
                meta = plugin.meta()

                if meta.plugin_id in self._plugins:
                    logger.warning(
                        "Duplicate plugin_id found, skipping",
                        extra={"plugin_id": meta.plugin_id, "source": "drop_in"},
                    )
                    continue

                self._plugins[meta.plugin_id] = plugin_class
                logger.info(
                    "Discovered plugin from drop-in",
                    extra={
                        "plugin_id": meta.plugin_id,
                        "name": meta.name,
                        "version": meta.version,
                        "path": str(item),
                    },
                )
            except Exception as e:
                logger.error(
                    "Failed to load plugin from drop-in",
                    extra={"package": item.name, "error": str(e)},
                    exc_info=True,
                )

    def get_plugin(self, plugin_id: str) -> Type[PluginBase] | None:
        """Get plugin class by ID.
        
        Args:
            plugin_id: Plugin identifier
            
        Returns:
            Plugin class or None if not found
        """
        return self._plugins.get(plugin_id)

    def list_plugins(self) -> dict[str, Type[PluginBase]]:
        """Get all registered plugins.
        
        Returns:
            Dictionary mapping plugin_id to plugin class
        """
        return self._plugins.copy()


# Global registry instance
registry = PluginRegistry()
