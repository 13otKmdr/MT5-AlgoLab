"""
State Manager for Paper Trading
Persists trading state to JSON to survive restarts
"""
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

from DiscoveryEngine.utils.atomic_file import atomic_write_json

logger = logging.getLogger(__name__)

class StateManager:
    def __init__(self, file_path: str = "live/state.json"):
        self.file_path = file_path
        self.state = self._load_state()

    def _load_state(self) -> Dict:
        """Load state from file or return default"""
        try:
            path = Path(self.file_path)
            if path.exists():
                with open(path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load state: {e}")
        
        # Default State
        return {
            "positions": [],
            "balance": 10000.0,
            "last_update": None,
            "history": []
        }

    def save_state(self):
        """Save current state to file"""
        try:
            self.state["last_update"] = datetime.now().isoformat()
            path = Path(self.file_path)
            path.parent.mkdir(exist_ok=True, parents=True)
            atomic_write_json(path, self.state, indent=2)
        except Exception as e:
            logger.error(f"Failed to save state: {e}")

    def add_position(self, position_data: Dict):
        """Add a new position"""
        self.state["positions"].append(position_data)
        self.save_state()

    def update_position(self, ticket: str, data: Dict):
        """Update an existing position"""
        for i, pos in enumerate(self.state["positions"]):
            if pos.get("ticket") == ticket:
                self.state["positions"][i].update(data)
                self.save_state()
                return

    def close_position(self, ticket: str, exit_data: Dict):
        """Move position to history"""
        for i, pos in enumerate(self.state["positions"]):
            if pos.get("ticket") == ticket:
                pos.update(exit_data)
                pos["status"] = "CLOSED"
                self.state["history"].append(pos)
                self.state["positions"].pop(i)
                
                # Update balance simulation
                profit = exit_data.get("profit", 0.0)
                self.state["balance"] += profit
                
                self.save_state()
                return

    def get_open_positions(self) -> List[Dict]:
        return self.state["positions"]
