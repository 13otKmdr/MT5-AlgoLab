"""
Atomic File Operations
Provides secure file writing utilities to prevent data corruption.
"""
import os
import json
import tempfile
import logging
from pathlib import Path
from typing import Any, Union

logger = logging.getLogger(__name__)

def atomic_write_json(filepath: Union[str, Path], data: Any, **kwargs):
    """
    Writes data to a JSON file atomically to prevent corruption.

    Args:
        filepath: Path to the target file
        data: Serializable data to write
        **kwargs: Additional arguments passed to json.dump
    """
    filepath = Path(filepath)
    dir_name = filepath.parent

    # Ensure directory exists
    if not dir_name.exists():
        try:
            dir_name.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            logger.error(f"Failed to create directory {dir_name}: {e}")
            raise

    temp_name = None
    try:
        # Create temp file in same directory to ensure atomic rename (os.replace)
        # delete=False is required to close the file before renaming on Windows (though we are on Linux, it's safer)
        # We manually manage deletion/renaming.
        with tempfile.NamedTemporaryFile('w', dir=str(dir_name), delete=False, suffix='.tmp') as f:
            json.dump(data, f, **kwargs)
            f.flush()
            os.fsync(f.fileno()) # Ensure write to disk
            temp_name = f.name

        # Atomic replacement
        os.replace(temp_name, str(filepath))

    except Exception as e:
        logger.error(f"Failed to atomically write to {filepath}: {e}")
        # Cleanup
        if temp_name and os.path.exists(temp_name):
            try:
                os.remove(temp_name)
            except OSError:
                pass
        raise
