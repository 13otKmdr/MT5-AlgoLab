
import importlib
import importlib.util
import pkgutil
import inspect
import logging
import sys
from pathlib import Path
from typing import Dict, Type, List
from .base import BaseIndicator

logger = logging.getLogger(__name__)

class IndicatorRegistry:
    """
    Central registry for all indicator plugins.

    Supports both built-in indicators (from DiscoveryEngine/indicators/)
    and custom user indicators (from ~/.mt5algolab/indicators/).

    USER_INDICATORS_LOADED - User indicators are automatically discovered and loaded
    """

    _indicators: Dict[str, Type[BaseIndicator]] = {}
    _loaded = False

    # User directory paths for custom indicators
    USER_BASE_DIR = Path.home() / '.mt5algolab'
    USER_DIR = USER_BASE_DIR / 'indicators'
    USER_INDICATORS_DIR = USER_DIR  # Alias for clarity

    @classmethod
    def _ensure_user_dir(cls):
        """Ensure user indicators directory exists"""
        try:
            cls.USER_DIR.mkdir(parents=True, exist_ok=True)
            logger.info(f"User indicators directory: {cls.USER_DIR}")
        except Exception as e:
            logger.error(f"Failed to create user directory {cls.USER_DIR}: {e}")
            raise

    @classmethod
    def load_all(cls):
        """
        Recursively discover and load all indicator plugins.

        Built-in indicators are loaded from DiscoveryEngine/indicators/{trigger,baseline,volume}/
        Custom indicators are loaded from ~/.mt5algolab/indicators/

        USER_INDICATORS_LOADED - Custom indicators from user directory are auto-discovered
        """
        if cls._loaded:
            return

        # Ensure user directory exists
        cls._ensure_user_dir()

        current_dir = Path(__file__).parent
        categories = ['trigger', 'baseline', 'volume']

        # Load built-in indicators
        for category in categories:
            category_path = current_dir / category
            if not category_path.exists():
                continue

            for file_path in category_path.glob("*.py"):
                if file_path.name == "__init__.py":
                    continue

                module_name = f"DiscoveryEngine.indicators.{category}.{file_path.stem}"

                try:
                    # 1. Import Module
                    logger.info(f"Attempting to import: {module_name}")
                    module = importlib.import_module(module_name)
                    logger.info(f"Successfully imported {module_name}")

                    # 2. Register Classes
                    for name, obj in inspect.getmembers(module):
                        if inspect.isclass(obj):
                             # Check inheritance using name to avoid identity mismatch
                             bases = [b.__name__ for b in obj.__mro__]
                             if 'BaseIndicator' in bases:
                                 if name != 'BaseIndicator':
                                     try:
                                         instance = obj()
                                         key = instance.name.upper()
                                         cls._indicators[key] = obj
                                         logger.info(f"REGISTERED: {key}")
                                     except Exception as ex:
                                          logger.error(f"Failed to instantiate {name}: {ex}")

                except Exception as e:
                    logger.error(f"Failed to load {module_name}: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    continue

        # Load user indicators from ~/.mt5algolab/indicators/
        logger.info("Loading custom indicators from user directory...")
        cls._load_user_indicators()

        cls._loaded = True
        logger.info(f"Registry loaded {len(cls._indicators)} indicators")

    @classmethod
    def _load_user_indicators(cls):
        """
        Load custom indicators from user directory.
        USER_INDICATORS_LOADED - This method enables hot-loading of user indicators
        """
        if not cls.USER_INDICATORS_DIR.exists():
            logger.info(f"User indicators directory does not exist: {cls.USER_INDICATORS_DIR}")
            return

        # Find all Python files in user directory
        user_indicator_files = list(cls.USER_INDICATORS_DIR.glob("*.py"))
        logger.info(f"Found {len(user_indicator_files)} user indicator files")

        if not user_indicator_files:
            logger.info("No custom indicators found in user directory")
            return

        # Add user directory to Python path if not already present
        user_dir_str = str(cls.USER_INDICATORS_DIR)
        if user_dir_str not in sys.path:
            sys.path.insert(0, user_dir_str)
            logger.debug(f"Added {user_dir_str} to sys.path")

        for file_path in user_indicator_files:
            if file_path.name.startswith("__"):
                continue

            module_name = file_path.stem

            try:
                # Import the user indicator module
                logger.info(f"Attempting to load custom indicator: {module_name}")
                spec = importlib.util.spec_from_file_location(module_name, file_path)
                if spec is None or spec.loader is None:
                    logger.error(f"Failed to load spec for {module_name}")
                    continue

                module = importlib.util.module_from_spec(spec)
                sys.modules[module_name] = module
                spec.loader.exec_module(module)

                # Register BaseIndicator subclasses
                for name, obj in inspect.getmembers(module):
                    if inspect.isclass(obj):
                        # Check inheritance using name to avoid identity mismatch
                        bases = [b.__name__ for b in obj.__mro__]
                        if 'BaseIndicator' in bases:
                            if name != 'BaseIndicator':
                                try:
                                    instance = obj()
                                    key = instance.name.upper()
                                    cls._indicators[key] = obj
                                    logger.info(f"REGISTERED CUSTOM: {key} from {module_name}")
                                except Exception as ex:
                                    logger.error(f"Failed to instantiate custom indicator {name}: {ex}")

            except Exception as e:
                logger.error(f"Failed to load custom indicator {module_name}: {e}")
                import traceback
                logger.error(traceback.format_exc())
                continue

        logger.info("User indicator loading complete")

    @classmethod
    def get_indicator(cls, name: str) -> Type[BaseIndicator]:
        if not cls._loaded:
            cls.load_all()
        return cls._indicators.get(name.upper())

    @classmethod
    def list_indicators(cls) -> List[str]:
        if not cls._loaded:
            cls.load_all()
        return list(cls._indicators.keys())

    @classmethod
    def reload(cls):
        """
        Reload all indicators, clearing the registry and loading fresh.

        This is useful when custom indicators have been added or modified
        and you want to refresh the registry without restarting the application.

        Returns:
            int: Number of indicators loaded after reload
        """
        logger.info("Reloading indicator registry...")

        # Clear the registry
        cls._indicators.clear()
        cls._loaded = False

        # Reload all indicators
        cls.load_all()

        logger.info(f"Registry reloaded with {len(cls._indicators)} indicators")
        return len(cls._indicators)
