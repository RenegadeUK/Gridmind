"""Main FastAPI application."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .database import Database
from .plugins.registry import registry
from .secrets import SecretsManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Configuration
CONFIG_ROOT = Path("/config")
DB_PATH = CONFIG_ROOT / "app.db"
LOGS_DIR = CONFIG_ROOT / "logs"
PLUGINS_DIR = CONFIG_ROOT / "plugins"
PLUGINS_LOCAL_DIR = PLUGINS_DIR / "local"
STATIC_DIR = Path(__file__).parent.parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Gridmind starting up")
    
    # Initialize /config directory structure
    initialize_config_dirs()
    
    # Initialize database
    db = Database(DB_PATH)
    await db.init_db()
    app.state.db = db
    
    # Initialize secrets manager
    secrets = SecretsManager()
    app.state.secrets = secrets
    
    # Discover plugins
    registry.discover_plugins(drop_in_dir=PLUGINS_LOCAL_DIR)
    
    logger.info("Gridmind startup complete")
    
    yield
    
    # Shutdown
    logger.info("Gridmind shutting down")
    await db.close()
    logger.info("Gridmind shutdown complete")


def initialize_config_dirs() -> None:
    """Initialize /config directory structure.
    
    Creates required subdirectories if they don't exist.
    Must start cleanly with empty /config directory.
    """
    dirs = [
        CONFIG_ROOT,
        LOGS_DIR,
        PLUGINS_DIR,
        PLUGINS_LOCAL_DIR,
        PLUGINS_DIR / "installed",
        PLUGINS_DIR / "data",
        PLUGINS_DIR / "cache",
    ]
    
    for dir_path in dirs:
        dir_path.mkdir(parents=True, exist_ok=True)
        logger.info("Initialized directory", extra={"path": str(dir_path)})


# Create FastAPI app
app = FastAPI(
    title="Gridmind",
    description="Local-first, security-focused power orchestration platform",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "0.1.0",
        "plugins": len(registry.list_plugins()),
    }


@app.get("/api/plugins")
async def list_plugins():
    """List all discovered plugins."""
    plugins_data = []
    for plugin_id, plugin_class in registry.list_plugins().items():
        plugin = plugin_class()
        meta = plugin.meta()
        plugins_data.append({
            "plugin_id": meta.plugin_id,
            "name": meta.name,
            "version": meta.version,
            "description": meta.description,
            "capabilities": plugin.capabilities(),
        })
    return {"plugins": plugins_data}


# Serve static files (frontend)
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
else:
    logger.warning("Static directory not found", extra={"path": str(STATIC_DIR)})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
