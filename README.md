# Gridmind

Local-first, security-focused power orchestration platform.

## Overview

Gridmind integrates pricing providers, smart devices, EV chargers, and other energy-related systems through a strict plugin architecture. All integrations are implemented as plugins, keeping the core provider-agnostic.

## Features

- **Local-first**: All data stays on your hardware
- **Security-first**: Passkeys (WebAuthn) authentication, encrypted secrets storage
- **Plugin architecture**: Extensible via Python plugins
- **Multi-instance support**: Run multiple configurations per integration
- **Provider-agnostic core**: No hard-coded provider assumptions

## Quick Start

### Development

```bash
# Install dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run application
uvicorn core.app:app --reload
```

### Docker

```bash
# Build image
docker build -t gridmind:latest .

# Run container
docker run -d \
  -p 8000:8000 \
  -v ./config:/config \
  -e GRIDMIND_DATA_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())") \
  gridmind:latest
```

## Configuration

All persistent data is stored under `/config`:

- `/config/app.db` - SQLite database
- `/config/logs/` - Application logs
- `/config/plugins/` - Plugin data and drop-in plugins

### Environment Variables

- `GRIDMIND_DATA_KEY_FILE` - Path to encryption key file (preferred)
- `GRIDMIND_DATA_KEYS` - Comma-separated Fernet keys (first is active)
- `GRIDMIND_DATA_KEY` - Single Fernet key (fallback)

Generate a key:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## Plugin Development

See [.github/copilot-instructions.md](.github/copilot-instructions.md) for detailed plugin development guidelines.

### Plugin Structure

```python
from core.plugins.base import PluginBase
from core.plugins.models import PluginMeta, PriceInterval
from pydantic import BaseModel

class MyPluginConfig(BaseModel):
    api_key: str

class MyPlugin(PluginBase):
    def meta(self) -> PluginMeta:
        return PluginMeta(
            plugin_id="myplugin",
            name="My Plugin",
            version="0.1.0"
        )
    
    def config_model(self) -> type[BaseModel]:
        return MyPluginConfig
    
    def capabilities(self) -> list[str]:
        return ["pricing.import"]
    
    async def validate_config(self, cfg: MyPluginConfig, core, instance_id: str) -> None:
        # Validate configuration
        pass
    
    async def fetch_prices(self, cfg: MyPluginConfig, start_utc, end_utc) -> list[PriceInterval]:
        # Fetch and return normalized price intervals
        pass
```

## Architecture

- **Core**: Provider-agnostic orchestration engine
- **Plugins**: All integrations (pricing, devices, actions)
- **Frontend**: React + TypeScript SPA (coming soon)

## Security

- **Authentication**: Passkeys (WebAuthn / FIDO2), optional OIDC
- **Encryption**: App-layer encryption for sensitive fields (Fernet)
- **Secrets**: Never logged, decrypted only in-memory
- **Cookies**: Secure+HttpOnly+SameSite
- **Timeouts**: All external API calls enforced

## Testing

```bash
# Run unit tests
pytest

# Run with coverage
pytest --cov=core --cov=plugins

# Run integration tests (requires real API credentials)
GRIDMIND_INTEGRATION_TESTS=1 pytest
```

## License

TBD

## Contributing

See [PROJECT_PLAN.md](PROJECT_PLAN.md) for development roadmap.
