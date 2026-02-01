
import importlib
import pkgutil
import inspect
import logging
from pathlib import Path
from typing import Dict, Type, List
from .base import BaseIndicator

logger = logging.getLogger(__name__)

class IndicatorRegistry:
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
        """Recursively discover and load all indicator plugins"""
        if cls._loaded:
            return

        # Ensure user directory exists
        cls._ensure_user_dir()

        current_dir = Path(__file__).parent
        categories = ['trigger', 'baseline', 'volume']
        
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

        cls._loaded = True
        logger.info(f"Registry loaded {len(cls._indicators)} indicators")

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
