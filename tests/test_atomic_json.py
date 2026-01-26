import os
import json
import pytest
from pathlib import Path
from DiscoveryEngine.utils.atomic_file import atomic_write_json

def test_atomic_write_basic(tmp_path):
    """Test basic write operation"""
    target_file = tmp_path / "test_data.json"
    data = {"key": "value", "number": 123}

    atomic_write_json(target_file, data)

    assert target_file.exists()
    with open(target_file, 'r') as f:
        loaded = json.load(f)
    assert loaded == data

def test_atomic_write_nested_dir(tmp_path):
    """Test creating directories if they don't exist"""
    target_file = tmp_path / "subdir" / "nested" / "test.json"
    data = {"status": "ok"}

    atomic_write_json(target_file, data)

    assert target_file.exists()
    assert (tmp_path / "subdir" / "nested").exists()
    with open(target_file, 'r') as f:
        loaded = json.load(f)
    assert loaded == data

def test_atomic_write_overwrite(tmp_path):
    """Test overwriting existing file"""
    target_file = tmp_path / "overwrite.json"

    # First write
    atomic_write_json(target_file, {"version": 1})
    with open(target_file, 'r') as f:
        assert json.load(f)["version"] == 1

    # Second write
    atomic_write_json(target_file, {"version": 2})
    with open(target_file, 'r') as f:
        assert json.load(f)["version"] == 2

def test_atomic_write_formatting(tmp_path):
    """Test passing kwargs like indent"""
    target_file = tmp_path / "formatted.json"
    data = {"a": 1, "b": 2}

    atomic_write_json(target_file, data, indent=2)

    with open(target_file, 'r') as f:
        content = f.read()

    # Check if it looks formatted (contains newlines/spaces)
    assert "\n" in content
    assert "  " in content
