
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

        Built-in indicators are loaded from DiscoveryEngine/indicators/{trigger,baseline,volume,trend,momentum,volatility,pilot}/
        Custom indicators are loaded from ~/.mt5algolab/indicators/

        USER_INDICATORS_LOADED - Custom indicators from user directory are auto-discovered
        """
        if cls._loaded:
            logger.debug("Registry already loaded, skipping")
            return

        logger.info("=" * 60)
        logger.info("LOADING INDICATOR REGISTRY")
        logger.info("=" * 60)

        # Ensure user directory exists
        cls._ensure_user_dir()

        current_dir = Path(__file__).parent
        categories = ['trigger', 'baseline', 'volume', 'trend', 'momentum', 'volatility', 'pilot']
        builtin_count = 0

        # Load built-in indicators
        logger.info("Loading built-in indicators...")
        for category in categories:
            category_path = current_dir / category
            if not category_path.exists():
                logger.debug(f"Category directory not found: {category_path}")
                continue

            logger.debug(f"Scanning {category} category...")
            category_files = list(category_path.glob("*.py"))
            logger.debug(f"Found {len(category_files)} files in {category}/")

            for file_path in category_files:
                if file_path.name == "__init__.py":
                    continue

                module_name = f"DiscoveryEngine.indicators.{category}.{file_path.stem}"

                try:
                    # 1. Import Module
                    logger.debug(f"Loading built-in: {module_name}")
                    module = importlib.import_module(module_name)
                    logger.debug(f"Successfully imported {module_name}")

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
                                         logger.debug(f"REGISTERED BUILTIN: {key}")
                                         builtin_count += 1
                                     except Exception as ex:
                                          logger.error(f"Failed to instantiate {name}: {ex}")

                except Exception as e:
                    logger.error(f"Failed to load {module_name}: {e}")
                    import traceback
                    logger.debug(traceback.format_exc())
                    continue

        logger.info(f"Loaded {builtin_count} built-in indicators")

        # Load user indicators from ~/.mt5algolab/indicators/
        logger.info("=" * 60)
        logger.info("LOADING CUSTOM INDICATORS")
        logger.info("=" * 60)
        cls._load_user_indicators()

        cls._loaded = True

        # Final summary
        custom_count = len(cls._indicators) - builtin_count
        logger.info("=" * 60)
        logger.info("REGISTRY LOADING COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Built-in indicators: {builtin_count}")
        logger.info(f"Custom indicators: {custom_count}")
        logger.info(f"Total indicators: {len(cls._indicators)}")
        logger.info("=" * 60)

    @classmethod
    def _validate_indicator_class(cls, indicator_class, module_name: str) -> tuple[bool, str]:
        """
        Validate that a custom indicator class has all required attributes and methods.

        Args:
            indicator_class: The class to validate
            module_name: Name of the module for error reporting

        Returns:
            tuple: (is_valid, error_message)
        """
        # Check if it's actually a BaseIndicator subclass
        bases = [b.__name__ for b in indicator_class.__mro__]
        if 'BaseIndicator' not in bases:
            return False, f"Class does not inherit from BaseIndicator"

        # Try to instantiate to check for missing required properties
        try:
            instance = indicator_class()
        except Exception as e:
            return False, f"Failed to instantiate: {str(e)}"

        # Check for required 'name' property
        if not hasattr(instance, 'name'):
            return False, "Missing required 'name' property (must be a @property)"

        try:
            name_value = instance.name
            if not isinstance(name_value, str) or not name_value.strip():
                return False, f"'name' property must be a non-empty string, got: {type(name_value).__name__}"
        except Exception as e:
            return False, f"Error accessing 'name' property: {str(e)}"

        # Check for required 'type' property
        if not hasattr(instance, 'type'):
            return False, "Missing required 'type' property (must be a @property)"

        try:
            type_value = instance.type
            valid_types = ['trigger', 'baseline', 'confirmation', 'volume']
            if type_value not in valid_types:
                return False, f"'type' property must be one of {valid_types}, got: '{type_value}'"
        except Exception as e:
            return False, f"Error accessing 'type' property: {str(e)}"

        # Check for required 'calculate' method
        if not hasattr(instance, 'calculate'):
            return False, "Missing required 'calculate' method"

        if not callable(instance.calculate):
            return False, f"'calculate' must be a method, got: {type(instance.calculate).__name__}"

        return True, ""

    @classmethod
    def _load_user_indicators(cls):
        """
        Load custom indicators from user directory.
        USER_INDICATORS_LOADED - This method enables hot-loading of user indicators
        """
        logger.debug("=" * 60)
        logger.debug("Starting custom indicator loading process")
        logger.debug("=" * 60)

        # Check if user directory exists
        if not cls.USER_INDICATORS_DIR.exists():
            logger.info(f"Custom indicators directory does not exist: {cls.USER_INDICATORS_DIR}")
            logger.debug(f"Expected location: {cls.USER_INDICATORS_DIR}")
            logger.debug("User indicators will be auto-loaded when directory is created")
            return

        logger.debug(f"Scanning custom indicators directory: {cls.USER_INDICATORS_DIR}")

        # Find all Python files in user directory
        user_indicator_files = list(cls.USER_INDICATORS_DIR.glob("*.py"))
        logger.debug(f"Found {len(user_indicator_files)} Python files in custom indicators directory")

        # Filter out __init__.py and other special files
        user_indicator_files = [f for f in user_indicator_files if not f.name.startswith("__")]
        logger.debug(f"After filtering: {len(user_indicator_files)} custom indicator files to process")

        if not user_indicator_files:
            logger.info("No custom indicator files found in user directory")
            logger.debug("Directory exists but contains no .py indicator files")
            logger.debug("Users can add custom indicators to: ~/.mt5algolab/indicators/")
            return

        # Log each file discovered
        for f in user_indicator_files:
            logger.debug(f"Discovered custom indicator file: {f.name}")

        # Add user directory to Python path if not already present
        user_dir_str = str(cls.USER_INDICATORS_DIR)
        if user_dir_str not in sys.path:
            sys.path.insert(0, user_dir_str)
            logger.debug(f"Added {user_dir_str} to Python sys.path")
        else:
            logger.debug(f"User directory already in sys.path: {user_dir_str}")

        # Track successful and failed loads
        successful_loads = 0
        failed_loads = 0
        skipped_files = 0

        logger.info(f"Loading {len(user_indicator_files)} custom indicators...")

        for file_path in user_indicator_files:
            if file_path.name.startswith("__"):
                logger.debug(f"Skipping special file: {file_path.name}")
                skipped_files += 1
                continue

            module_name = file_path.stem

            try:
                # Import the user indicator module
                logger.debug(f"Processing: {module_name} from {file_path}")

                spec = importlib.util.spec_from_file_location(module_name, file_path)
                if spec is None or spec.loader is None:
                    logger.error(f"Failed to create import spec for custom indicator: {module_name}")
                    logger.error(f"File path: {file_path}")
                    failed_loads += 1
                    continue

                logger.debug(f"Created import spec for {module_name}")

                module = importlib.util.module_from_spec(spec)
                sys.modules[module_name] = module
                logger.debug(f"Executing module: {module_name}")
                spec.loader.exec_module(module)
                logger.debug(f"Module {module_name} executed successfully")

                # Inspect module for BaseIndicator subclasses
                classes_found = inspect.getmembers(module, inspect.isclass)
                logger.debug(f"Found {len(classes_found)} classes in {module_name}")

                indicator_registered = False

                # Register BaseIndicator subclasses
                for name, obj in classes_found:
                    # Check inheritance using name to avoid identity mismatch
                    bases = [b.__name__ for b in obj.__mro__]
                    logger.debug(f"Class {name} has MRO: {bases}")

                    if 'BaseIndicator' in bases and name != 'BaseIndicator':
                        # Validate the indicator class before registering
                        logger.debug(f"Validating custom indicator class: {name}")
                        is_valid, error_msg = cls._validate_indicator_class(obj, module_name)

                        if not is_valid:
                            logger.error(f"✗ Invalid custom indicator '{name}' in {module_name}:")
                            logger.error(f"  Reason: {error_msg}")
                            logger.error(f"  File: {file_path}")
                            logger.error(f"  Hint: Ensure your indicator class has all required properties: name, type, and calculate method")
                            failed_loads += 1
                            continue

                        try:
                            instance = obj()
                            key = instance.name.upper()

                            # Check for name conflicts
                            if key in cls._indicators:
                                logger.warning(f"⚠ Indicator name conflict: '{key}' already exists in registry")
                                logger.warning(f"  Skipping duplicate from {module_name}")
                                logger.warning(f"  Original class: {cls._indicators[key].__name__}")
                                logger.warning(f"  Duplicate class: {name}")
                                skipped_files += 1
                                continue

                            cls._indicators[key] = obj
                            logger.info(f"✓ REGISTERED CUSTOM: {key} from {module_name}")
                            logger.debug(f"  - Class: {name}")
                            logger.debug(f"  - Indicator name: {instance.name}")
                            logger.debug(f"  - Indicator type: {instance.type}")
                            logger.debug(f"  - Registry key: {key}")
                            successful_loads += 1
                            indicator_registered = True
                        except Exception as ex:
                            logger.error(f"✗ Unexpected error registering {name}: {ex}")
                            logger.debug(f"Module: {module_name}, Class: {name}")
                            import traceback
                            logger.debug(traceback.format_exc())
                            failed_loads += 1

                if not indicator_registered:
                    logger.warning(f"No BaseIndicator subclasses found in {module_name}")
                    logger.debug(f"File: {file_path} - Ensure your custom indicator class inherits from BaseIndicator")

            except Exception as e:
                logger.error(f"✗ Failed to load custom indicator {module_name}: {e}")
                logger.error(f"File: {file_path}")
                import traceback
                logger.debug(traceback.format_exc())
                failed_loads += 1
                continue

        # Summary logging
        logger.info("=" * 60)
        logger.info("Custom Indicator Loading Summary")
        logger.info("=" * 60)
        logger.info(f"✓ Successfully loaded: {successful_loads} custom indicators")
        if failed_loads > 0:
            logger.warning(f"✗ Failed to load: {failed_loads} custom indicators")
        if skipped_files > 0:
            logger.debug(f"⊘ Skipped: {skipped_files} special files")
        logger.info(f"Total custom indicators now in registry: {successful_loads}")
        logger.debug("=" * 60)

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
        logger.info("=" * 60)
        logger.info("RELOADING INDICATOR REGISTRY")
        logger.info("=" * 60)

        # Log current state before reload
        before_count = len(cls._indicators)
        logger.info(f"Indicators before reload: {before_count}")

        # Clear the registry
        cls._indicators.clear()
        cls._loaded = False
        logger.debug("Registry cleared")

        # Reload all indicators
        logger.info("Reloading all indicators (built-in + custom)...")
        cls.load_all()

        after_count = len(cls._indicators)
        logger.info(f"Indicators after reload: {after_count}")

        if after_count > before_count:
            logger.info(f"✓ Added {after_count - before_count} new indicators")
        elif after_count < before_count:
            logger.warning(f"⚠ Lost {before_count - after_count} indicators during reload")
        else:
            logger.debug("Indicator count unchanged")

        logger.info("=" * 60)
        logger.info("RELOAD COMPLETE")
        logger.info("=" * 60)

        return len(cls._indicators)
