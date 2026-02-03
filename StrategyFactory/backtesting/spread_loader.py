"""
Spread Configuration Loader - Load and manage spread settings for backtesting

Supports:
- Per-symbol base spread configuration
- Session transition multipliers (Asian open, London open, NY open, overnight)
- News event multipliers (high/medium impact)
- Symbol categories (forex majors/minors/exotics, commodities, indices, crypto)

Usage:
    loader = SpreadConfigLoader()

    # Get base spread for a symbol
    spread = loader.get_base_spread("EURUSD")

    # Get spread with session multiplier
    spread = loader.get_spread_with_multiplier("EURUSD", session="london_open")

    # Get all available symbols
    symbols = loader.list_symbols()

    # Get spread for category
    spreads = loader.get_spreads_for_category("forex_majors")
"""

import json
from pathlib import Path
from typing import Optional, Dict, List, Any
import logging

logger = logging.getLogger(__name__)


class SpreadConfigLoader:
    """Load and manage spread configuration for realistic backtesting"""

    # Default configuration values
    DEFAULT_BASE_SPREAD = 0.0001
    DEFAULT_SESSION_MULTIPLIER = 1.0
    DEFAULT_NEWS_MULTIPLIER = 1.0
    DEFAULT_MAX_MULTIPLIER = 5.0

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize loader with configuration path

        Args:
            config_path: Path to spread configuration JSON file
                         If None, uses default StrategyFactory/config/spread_config.json
                         Example: StrategyFactory/config/spread_config.json
        """
        if config_path is None:
            # Default path relative to this file
            config_path = Path(__file__).parent.parent / "config" / "spread_config.json"
        else:
            config_path = Path(config_path)

        self.config_path = config_path
        self._cache = None  # Cache for loaded configuration

    def load_config(self, force_reload: bool = False) -> Dict[str, Any]:
        """
        Load spread configuration from JSON file

        Args:
            force_reload: If True, bypass cache and reload from file

        Returns:
            Dictionary with spread configuration or empty dict if not found
        """
        # Check cache first
        if self._cache is not None and not force_reload:
            return self._cache.copy()

        # Check if config file exists
        if not self.config_path.exists():
            logger.warning(f"No spread configuration file found at {self.config_path}")
            return self._get_default_config()

        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)

            # Validate configuration structure
            if not self._validate_config(config):
                logger.error(f"Invalid spread configuration structure in {self.config_path}")
                return self._get_default_config()

            self._cache = config
            logger.info(f"Loaded spread configuration from {self.config_path.name}")
            return config.copy()

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from {self.config_path}: {e}")
            return self._get_default_config()
        except Exception as e:
            logger.error(f"Error loading {self.config_path}: {e}")
            return self._get_default_config()

    def _validate_config(self, config: Dict[str, Any]) -> bool:
        """
        Validate spread configuration structure

        Args:
            config: Configuration dictionary to validate

        Returns:
            True if configuration is valid, False otherwise
        """
        required_keys = ['multipliers', 'symbols', 'defaults']

        for key in required_keys:
            if key not in config:
                logger.error(f"Missing required configuration key: {key}")
                return False

        # Validate multipliers structure
        if 'session_transitions' not in config['multipliers']:
            logger.error("Missing 'session_transitions' in multipliers")
            return False

        if 'news_events' not in config['multipliers']:
            logger.error("Missing 'news_events' in multipliers")
            return False

        # Validate defaults
        required_defaults = ['base_spread', 'session_multiplier', 'news_multiplier', 'max_spread_multiplier']
        for key in required_defaults:
            if key not in config['defaults']:
                logger.error(f"Missing required default: {key}")
                return False

        return True

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default spread configuration"""
        return {
            'multipliers': {
                'session_transitions': {
                    'asian_open': {'multiplier': 1.0, 'duration_minutes': 120},
                    'london_open': {'multiplier': 1.0, 'duration_minutes': 120},
                    'ny_open': {'multiplier': 1.0, 'duration_minutes': 120},
                    'overnight': {'multiplier': 1.0, 'duration_minutes': 240}
                },
                'news_events': {
                    'high_impact': {'multiplier': 1.0, 'duration_minutes': 15},
                    'medium_impact': {'multiplier': 1.0, 'duration_minutes': 10}
                }
            },
            'symbols': {},
            'defaults': {
                'base_spread': self.DEFAULT_BASE_SPREAD,
                'session_multiplier': self.DEFAULT_SESSION_MULTIPLIER,
                'news_multiplier': self.DEFAULT_NEWS_MULTIPLIER,
                'max_spread_multiplier': self.DEFAULT_MAX_MULTIPLIER
            }
        }

    def get_base_spread(self, symbol: str) -> float:
        """
        Get base spread for a symbol

        Args:
            symbol: Symbol name (e.g., 'EURUSD', 'GBPUSD')

        Returns:
            Base spread in price units, or default if not found
        """
        config = self.load_config()
        symbol_upper = symbol.upper()

        # Search through all symbol categories
        for category in config['symbols'].values():
            if symbol_upper in category:
                return category[symbol_upper]['base_spread']

        # Use default if symbol not found
        logger.debug(f"Symbol {symbol} not found in config, using default spread")
        return config['defaults']['base_spread']

    def get_spread_with_multiplier(
        self,
        symbol: str,
        session: Optional[str] = None,
        news_impact: Optional[str] = None
    ) -> float:
        """
        Calculate spread with applicable multipliers

        Args:
            symbol: Symbol name (e.g., 'EURUSD', 'GBPUSD')
            session: Session transition name ('asian_open', 'london_open', 'ny_open', 'overnight')
            news_impact: News impact level ('high_impact', 'medium_impact', None)

        Returns:
            Final spread with multipliers applied, capped at max multiplier
        """
        config = self.load_config()

        # Get base spread
        base_spread = self.get_base_spread(symbol)

        # Apply multipliers
        multiplier = 1.0

        if session:
            session_key = session.lower()
            if session_key in config['multipliers']['session_transitions']:
                session_config = config['multipliers']['session_transitions'][session_key]
                multiplier *= session_config['multiplier']

        if news_impact:
            news_key = news_impact.lower()
            if news_key in config['multipliers']['news_events']:
                news_config = config['multipliers']['news_events'][news_key]
                multiplier *= news_config['multiplier']

        # Cap multiplier at maximum
        max_multiplier = config['defaults']['max_spread_multiplier']
        multiplier = min(multiplier, max_multiplier)

        return base_spread * multiplier

    def get_session_multiplier(self, session: str) -> float:
        """
        Get spread multiplier for a specific session transition

        Args:
            session: Session name ('asian_open', 'london_open', 'ny_open', 'overnight')

        Returns:
            Multiplier value, or 1.0 if not found
        """
        config = self.load_config()
        session_key = session.lower()

        if session_key in config['multipliers']['session_transitions']:
            return config['multipliers']['session_transitions'][session_key]['multiplier']

        logger.debug(f"Session {session} not found, using multiplier 1.0")
        return 1.0

    def get_news_multiplier(self, impact: str) -> float:
        """
        Get spread multiplier for a specific news impact level

        Args:
            impact: Impact level ('high_impact', 'medium_impact')

        Returns:
            Multiplier value, or 1.0 if not found
        """
        config = self.load_config()
        impact_key = impact.lower()

        if impact_key in config['multipliers']['news_events']:
            return config['multipliers']['news_events'][impact_key]['multiplier']

        logger.debug(f"News impact {impact} not found, using multiplier 1.0")
        return 1.0

    def list_symbols(self, category: Optional[str] = None) -> List[str]:
        """
        List available symbols in the configuration

        Args:
            category: Filter by symbol category (e.g., 'forex_majors', 'commodities')
                      If None, returns all symbols from all categories

        Returns:
            List of symbol names
        """
        config = self.load_config()
        symbols = []

        if category:
            if category in config['symbols']:
                symbols = list(config['symbols'][category].keys())
            else:
                logger.warning(f"Category {category} not found in configuration")
        else:
            # Collect all symbols from all categories
            for category_symbols in config['symbols'].values():
                symbols.extend(category_symbols.keys())

        return sorted(symbols)

    def list_categories(self) -> List[str]:
        """
        List all symbol categories in the configuration

        Returns:
            List of category names
        """
        config = self.load_config()
        return list(config['symbols'].keys())

    def get_spreads_for_category(self, category: str) -> Dict[str, float]:
        """
        Get base spreads for all symbols in a category

        Args:
            category: Category name (e.g., 'forex_majors', 'commodities')

        Returns:
            Dictionary mapping symbol names to base spreads
        """
        config = self.load_config()

        if category not in config['symbols']:
            logger.warning(f"Category {category} not found in configuration")
            return {}

        spreads = {}
        for symbol, symbol_config in config['symbols'][category].items():
            spreads[symbol] = symbol_config['base_spread']

        return spreads

    def get_symbol_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get full configuration for a specific symbol

        Args:
            symbol: Symbol name (e.g., 'EURUSD', 'GBPUSD')

        Returns:
            Dictionary with symbol configuration (base_spread, description, typical_spread_pips)
            or None if not found
        """
        config = self.load_config()
        symbol_upper = symbol.upper()

        for category in config['symbols'].values():
            if symbol_upper in category:
                return category[symbol_upper].copy()

        return None

    def get_max_multiplier(self) -> float:
        """Get maximum allowed spread multiplier"""
        config = self.load_config()
        return config['defaults']['max_spread_multiplier']

    def get_session_duration(self, session: str) -> int:
        """
        Get duration in minutes for a session transition

        Args:
            session: Session name ('asian_open', 'london_open', 'ny_open', 'overnight')

        Returns:
            Duration in minutes, or 0 if not found
        """
        config = self.load_config()
        session_key = session.lower()

        if session_key in config['multipliers']['session_transitions']:
            return config['multipliers']['session_transitions'][session_key]['duration_minutes']

        return 0

    def get_news_duration(self, impact: str) -> int:
        """
        Get duration in minutes for a news impact level

        Args:
            impact: Impact level ('high_impact', 'medium_impact')

        Returns:
            Duration in minutes, or 0 if not found
        """
        config = self.load_config()
        impact_key = impact.lower()

        if impact_key in config['multipliers']['news_events']:
            return config['multipliers']['news_events'][impact_key]['duration_minutes']

        return 0

    def get_all_session_transitions(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all session transition configurations

        Returns:
            Dictionary mapping session names to their configurations
        """
        config = self.load_config()
        return config['multipliers']['session_transitions'].copy()

    def get_all_news_multipliers(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all news event multiplier configurations

        Returns:
            Dictionary mapping impact levels to their configurations
        """
        config = self.load_config()
        return config['multipliers']['news_events'].copy()


def create_sample_config(output_path: str = "StrategyFactory/config/spread_config.json"):
    """
    Create a sample spread configuration file

    Args:
        output_path: Path where to save the sample configuration
    """
    sample_config = {
        "description": "Spread configuration for backtesting with realistic widening",
        "version": "1.0",
        "multipliers": {
            "session_transitions": {
                "asian_open": {
                    "multiplier": 1.5,
                    "description": "Spread multiplier during Asian session open",
                    "duration_minutes": 120
                },
                "london_open": {
                    "multiplier": 2.0,
                    "description": "Spread multiplier during London session open",
                    "duration_minutes": 120
                },
                "ny_open": {
                    "multiplier": 1.8,
                    "description": "Spread multiplier during New York session open",
                    "duration_minutes": 120
                },
                "overnight": {
                    "multiplier": 1.3,
                    "description": "Spread multiplier during overnight periods",
                    "duration_minutes": 240
                }
            },
            "news_events": {
                "high_impact": {
                    "multiplier": 3.0,
                    "description": "Spread multiplier during high-impact news",
                    "duration_minutes": 15
                },
                "medium_impact": {
                    "multiplier": 2.0,
                    "description": "Spread multiplier during medium-impact news",
                    "duration_minutes": 10
                }
            }
        },
        "symbols": {
            "forex_majors": {
                "EURUSD": {
                    "base_spread": 0.0001,
                    "description": "Euro / US Dollar",
                    "typical_spread_pips": 1.0
                },
                "GBPUSD": {
                    "base_spread": 0.0001,
                    "description": "British Pound / US Dollar",
                    "typical_spread_pips": 1.0
                }
            },
            "commodities": {
                "XAUUSD": {
                    "base_spread": 0.30,
                    "description": "Gold",
                    "typical_spread_pips": 30.0
                }
            }
        },
        "defaults": {
            "base_spread": 0.0001,
            "session_multiplier": 1.0,
            "news_multiplier": 1.0,
            "max_spread_multiplier": 5.0
        }
    }

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        json.dump(sample_config, f, indent=4)

    print(f"Sample configuration saved to: {output_path}")
