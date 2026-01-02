"""Tests for secrets management."""

import os

import pytest

from core.secrets import SecretsManager


@pytest.fixture
def secrets_manager():
    """Create SecretsManager with ephemeral key."""
    # Ensure no env vars interfere
    for key in ["GRIDMIND_DATA_KEY_FILE", "GRIDMIND_DATA_KEYS", "GRIDMIND_DATA_KEY"]:
        os.environ.pop(key, None)
    return SecretsManager()


@pytest.mark.asyncio
async def test_set_and_get_secret(secrets_manager):
    """Test storing and retrieving a secret."""
    instance_id = "test-instance-123"
    key = "api_key"
    value = "super-secret-value"

    await secrets_manager.set(instance_id, key, value)
    retrieved = await secrets_manager.get(instance_id, key)

    assert retrieved == value


@pytest.mark.asyncio
async def test_get_nonexistent_secret(secrets_manager):
    """Test retrieving non-existent secret returns None."""
    result = await secrets_manager.get("nonexistent", "key")
    assert result is None


@pytest.mark.asyncio
async def test_delete_secret(secrets_manager):
    """Test deleting a secret."""
    instance_id = "test-instance-456"
    key = "token"
    value = "secret-token"

    await secrets_manager.set(instance_id, key, value)
    await secrets_manager.delete(instance_id, key)
    
    retrieved = await secrets_manager.get(instance_id, key)
    assert retrieved is None


@pytest.mark.asyncio
async def test_list_keys(secrets_manager):
    """Test listing secret keys."""
    instance_id = "test-instance-789"
    
    await secrets_manager.set(instance_id, "key1", "value1")
    await secrets_manager.set(instance_id, "key2", "value2")
    
    keys = await secrets_manager.list_keys(instance_id)
    assert set(keys) == {"key1", "key2"}


@pytest.mark.asyncio
async def test_delete_all_secrets(secrets_manager):
    """Test deleting all secrets for an instance."""
    instance_id = "test-instance-abc"
    
    await secrets_manager.set(instance_id, "key1", "value1")
    await secrets_manager.set(instance_id, "key2", "value2")
    await secrets_manager.delete_all(instance_id)
    
    keys = await secrets_manager.list_keys(instance_id)
    assert keys == []


@pytest.mark.asyncio
async def test_multiple_instances_isolated(secrets_manager):
    """Test that secrets are isolated between instances."""
    instance1 = "instance-1"
    instance2 = "instance-2"
    
    await secrets_manager.set(instance1, "shared_key", "value1")
    await secrets_manager.set(instance2, "shared_key", "value2")
    
    value1 = await secrets_manager.get(instance1, "shared_key")
    value2 = await secrets_manager.get(instance2, "shared_key")
    
    assert value1 == "value1"
    assert value2 == "value2"
