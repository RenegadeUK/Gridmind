"""Secrets management with encryption at rest."""

import logging
import os
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet, MultiFernet

logger = logging.getLogger(__name__)


class SecretsManager:
    """Manages encrypted secrets storage.
    
    Encryption keys loaded from (in order of preference):
    1. GRIDMIND_DATA_KEY_FILE - Path to key file
    2. GRIDMIND_DATA_KEYS - Comma-separated keys (first is active)
    3. GRIDMIND_DATA_KEY - Single key
    """

    def __init__(self) -> None:
        self._fernet = self._load_encryption_keys()
        self._secrets: dict[str, dict[str, str]] = {}  # instance_id -> {key -> encrypted_value}

    def _load_encryption_keys(self) -> MultiFernet:
        """Load encryption keys from environment variables."""
        keys: list[bytes] = []

        # Try loading from file first
        key_file = os.getenv("GRIDMIND_DATA_KEY_FILE")
        if key_file:
            key_path = Path(key_file)
            if key_path.exists():
                try:
                    key_data = key_path.read_text().strip()
                    # Support multiple keys in file (one per line)
                    for line in key_data.splitlines():
                        line = line.strip()
                        if line and not line.startswith("#"):
                            keys.append(line.encode())
                    logger.info(
                        "Loaded encryption keys from file",
                        extra={"file": key_file, "key_count": len(keys)},
                    )
                except Exception as e:
                    logger.error(
                        "Failed to load encryption keys from file",
                        extra={"file": key_file, "error": str(e)},
                    )
                    raise
            else:
                logger.warning(
                    "GRIDMIND_DATA_KEY_FILE specified but file not found",
                    extra={"file": key_file},
                )

        # Try GRIDMIND_DATA_KEYS (comma-separated)
        if not keys:
            keys_str = os.getenv("GRIDMIND_DATA_KEYS")
            if keys_str:
                for key in keys_str.split(","):
                    key = key.strip()
                    if key:
                        keys.append(key.encode())
                logger.info(
                    "Loaded encryption keys from GRIDMIND_DATA_KEYS",
                    extra={"key_count": len(keys)},
                )

        # Fallback to GRIDMIND_DATA_KEY
        if not keys:
            key_str = os.getenv("GRIDMIND_DATA_KEY")
            if key_str:
                keys.append(key_str.strip().encode())
                logger.info("Loaded encryption key from GRIDMIND_DATA_KEY")

        # Generate a key if none provided (dev only - warn loudly)
        if not keys:
            logger.warning(
                "No encryption keys found in environment - generating ephemeral key. "
                "Data will not be recoverable after restart! "
                "Set GRIDMIND_DATA_KEY_FILE, GRIDMIND_DATA_KEYS, or GRIDMIND_DATA_KEY."
            )
            keys.append(Fernet.generate_key())

        # Create MultiFernet for key rotation support
        # First key is used for encryption, all keys tried for decryption
        fernets = [Fernet(key) for key in keys]
        return MultiFernet(fernets)

    async def set(self, instance_id: str, key: str, value: str) -> None:
        """Store encrypted secret.
        
        Args:
            instance_id: Plugin instance UUID
            key: Secret key name
            value: Secret value (will be encrypted)
        """
        encrypted = self._fernet.encrypt(value.encode()).decode()
        
        if instance_id not in self._secrets:
            self._secrets[instance_id] = {}
        
        self._secrets[instance_id][key] = encrypted
        
        logger.info(
            "Secret stored",
            extra={"instance_id": instance_id, "key": key},
        )

    async def get(self, instance_id: str, key: str) -> Optional[str]:
        """Retrieve and decrypt secret.
        
        Args:
            instance_id: Plugin instance UUID
            key: Secret key name
            
        Returns:
            Decrypted secret value or None if not found
        """
        if instance_id not in self._secrets:
            return None
        
        encrypted = self._secrets[instance_id].get(key)
        if not encrypted:
            return None
        
        try:
            decrypted = self._fernet.decrypt(encrypted.encode()).decode()
            return decrypted
        except Exception as e:
            logger.error(
                "Failed to decrypt secret",
                extra={"instance_id": instance_id, "key": key, "error": str(e)},
            )
            return None

    async def delete(self, instance_id: str, key: str) -> None:
        """Delete secret.
        
        Args:
            instance_id: Plugin instance UUID
            key: Secret key name
        """
        if instance_id in self._secrets:
            self._secrets[instance_id].pop(key, None)
            logger.info(
                "Secret deleted",
                extra={"instance_id": instance_id, "key": key},
            )

    async def list_keys(self, instance_id: str) -> list[str]:
        """List all secret keys for an instance.
        
        Args:
            instance_id: Plugin instance UUID
            
        Returns:
            List of secret key names
        """
        if instance_id not in self._secrets:
            return []
        return list(self._secrets[instance_id].keys())

    async def delete_all(self, instance_id: str) -> None:
        """Delete all secrets for an instance.
        
        Args:
            instance_id: Plugin instance UUID
        """
        if instance_id in self._secrets:
            del self._secrets[instance_id]
            logger.info(
                "All secrets deleted for instance",
                extra={"instance_id": instance_id},
            )
