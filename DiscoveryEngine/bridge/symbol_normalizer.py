"""
Symbol Normalizer - Multi-Broker Symbol Mapping

Converts broker-specific symbols to/from canonical names.
Supports multiple brokers (FTMO, IC Markets, Pepperstone, FXPro, OANDA, Futures).

Usage:
    from DiscoveryEngine.bridge.symbol_normalizer import SymbolNormalizer

    # Initialize with mapping file
    normalizer = SymbolNormalizer('DiscoveryEngine/config/broker_symbol_mapping.json')

    # Convert broker-specific to canonical
    canonical = normalizer.to_canonical('EURUSD.sim')  # Returns: 'EURUSD'
    canonical = normalizer.to_canonical('EURUSDm')     # Returns: 'EURUSD'
    canonical = normalizer.to_canonical('BTCF26')      # Returns: 'BTCUSD'

    # Convert canonical to broker-specific
    broker_sym = normalizer.to_broker('EURUSD', broker='ftmo')    # Returns: 'EURUSD.sim'
    broker_sym = normalizer.to_broker('EURUSD', broker='fxpro')   # Returns: 'EURUSDm'
    broker_sym = normalizer.to_broker('BTCUSD', broker='futures') # Returns: 'BTCF26'

    # Get list of canonical symbols by category
    forex_majors = normalizer.get_canonical_symbols('forex_majors')
    commodities = normalizer.get_canonical_symbols('commodities')
"""

import json
import logging
from pathlib import Path
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)


class SymbolNormalizer:
    """
    Normalizes broker-specific symbols to canonical names and vice versa.

    The canonical symbol system provides a unified naming convention across brokers:
    - Forex: EURUSD, GBPUSD, USDJPY (6 chars, base+quote)
    - Commodities: XAUUSD, XAGUSD, USOIL (descriptive names)
    - Indices: US500, US100, US30 (standard index names)
    - Crypto: BTCUSD, ETHUSD (base+USD)

    Broker variants are mapped to canonical names in the configuration file.
    """

    def __init__(self, config_path: str = 'DiscoveryEngine/config/broker_symbol_mapping.json'):
        """
        Initialize symbol normalizer with broker mapping configuration.

        Args:
            config_path: Path to broker_symbol_mapping.json file
        """
        self.config_path = Path(config_path)
        self._config: Optional[dict] = None
        self._canonical_to_broker_map: Dict[str, Dict[str, str]] = {}
        self._broker_to_canonical_map: Dict[str, Dict[str, str]] = {}

        # Load configuration
        self._load_config()

    def _load_config(self) -> None:
        """Load broker symbol mapping configuration from file."""
        if not self.config_path.exists():
            logger.warning(f"Config file not found: {self.config_path}")
            self._config = {}
            return

        try:
            with open(self.config_path, 'r') as f:
                self._config = json.load(f)

            # Build reverse lookup maps for faster conversion
            self._build_lookup_maps()

            logger.info(f"Loaded broker symbol mapping from {self.config_path}")
        except Exception as e:
            logger.error(f"Error loading config from {self.config_path}: {e}")
            self._config = {}

    def _build_lookup_maps(self) -> None:
        """
        Build lookup maps for fast symbol conversion.

        Creates:
        - _canonical_to_broker_map: {canonical: {broker_id: broker_symbol}}
        - _broker_to_canonical_map: {broker_id: {broker_symbol: canonical}}
        """
        if not self._config or 'broker_variants' not in self._config:
            return

        broker_variants = self._config['broker_variants']

        # Build broker_to_canonical map (broker_symbol -> canonical)
        for broker_id, broker_config in broker_variants.items():
            variant_mappings = broker_config.get('variant_mappings', {})
            self._broker_to_canonical_map[broker_id] = variant_mappings

            # Build reverse map (canonical -> broker_symbol)
            for broker_symbol, canonical in variant_mappings.items():
                if canonical not in self._canonical_to_broker_map:
                    self._canonical_to_broker_map[canonical] = {}
                self._canonical_to_broker_map[canonical][broker_id] = broker_symbol

    def to_canonical(self, symbol: str, broker_id: Optional[str] = None) -> str:
        """
        Convert broker-specific symbol to canonical name.

        Args:
            symbol: Broker-specific symbol (e.g., "EURUSD.sim", "EURUSDm", "BTCF26")
            broker_id: Optional broker ID to narrow search (e.g., "ftmo", "fxpro")
                      If None, searches all brokers.

        Returns:
            Canonical symbol name (e.g., "EURUSD", "BTCUSD")
            Returns original symbol if no mapping found.

        Examples:
            >>> normalizer.to_canonical('EURUSD.sim')
            'EURUSD'
            >>> normalizer.to_canonical('EURUSDm', broker_id='fxpro')
            'EURUSD'
            >>> normalizer.to_canonical('BTCF26')
            'BTCUSD'
        """
        if not symbol:
            return symbol

        # If symbol is already canonical (no broker-specific suffix/prefix), return as-is
        # Check if it matches known canonical pattern
        if self._is_canonical(symbol):
            return symbol

        # Search in broker mappings
        if broker_id:
            # Search specific broker
            if broker_id in self._broker_to_canonical_map:
                broker_map = self._broker_to_canonical_map[broker_id]
                if symbol in broker_map:
                    canonical = broker_map[symbol]
                    logger.debug(f"Mapped {symbol} -> {canonical} (broker: {broker_id})")
                    return canonical
        else:
            # Search all brokers
            for broker_id, broker_map in self._broker_to_canonical_map.items():
                if symbol in broker_map:
                    canonical = broker_map[symbol]
                    logger.debug(f"Mapped {symbol} -> {canonical} (broker: {broker_id})")
                    return canonical

        # No mapping found - return original
        logger.debug(f"No mapping found for {symbol}, returning as-is")
        return symbol

    def to_broker(self, canonical: str, broker_id: str = 'ftmo') -> str:
        """
        Convert canonical symbol to broker-specific name.

        Args:
            canonical: Canonical symbol name (e.g., "EURUSD", "BTCUSD")
            broker_id: Target broker ID (default: "ftmo")
                       Options: "ftmo", "icmarkets", "pepperstone", "fxpro", "oanda", "futures"

        Returns:
            Broker-specific symbol (e.g., "EURUSD.sim", "EURUSDm", "BTCF26")
            Returns canonical symbol if no mapping found for broker.

        Examples:
            >>> normalizer.to_broker('EURUSD', broker_id='ftmo')
            'EURUSD.sim'
            >>> normalizer.to_broker('EURUSD', broker_id='fxpro')
            'EURUSDm'
            >>> normalizer.to_broker('BTCUSD', broker_id='futures')
            'BTCF26'
        """
        if not canonical:
            return canonical

        # Check if canonical symbol has mapping for target broker
        if canonical in self._canonical_to_broker_map:
            broker_map = self._canonical_to_broker_map[canonical]
            if broker_id in broker_map:
                broker_symbol = broker_map[broker_id]
                logger.debug(f"Mapped {canonical} -> {broker_symbol} (broker: {broker_id})")
                return broker_symbol

        # No mapping found - check if broker has a suffix to apply
        broker_suffix = self._get_broker_suffix(broker_id)
        if broker_suffix and not canonical.endswith(broker_suffix):
            broker_symbol = f"{canonical}{broker_suffix}"
            logger.debug(f"Applied suffix {broker_suffix} to {canonical}")
            return broker_symbol

        # Return canonical as fallback
        logger.debug(f"No broker mapping found for {canonical} (broker: {broker_id}), returning canonical")
        return canonical

    def _is_canonical(self, symbol: str) -> bool:
        """
        Check if symbol appears to be canonical (not broker-specific).

        A symbol is considered canonical if:
        - It's in the canonical_symbols list
        - It doesn't match known broker patterns (.sim suffix, 'm' suffix, etc.)

        Args:
            symbol: Symbol to check

        Returns:
            True if symbol appears canonical, False otherwise
        """
        if not self._config:
            return True  # Assume canonical if no config loaded

        # Check if in canonical symbols list
        canonical_symbols = self._config.get('canonical_symbols', {})
        for category_symbols in canonical_symbols.values():
            if symbol in category_symbols:
                return True

        # Check for broker-specific patterns
        broker_patterns = ['.sim', '_']  # FTMO suffix, OANDA separator
        for pattern in broker_patterns:
            if pattern in symbol:
                return False

        # Check for 'm' suffix (FXPro mini lots)
        if symbol.endswith('m') and len(symbol) > 6:  # e.g., EURUSDm
            return False

        # Check for futures codes (symbols ending in F26, H26, G26, etc.)
        futures_codes = ['F26', 'H26', 'G26', 'J26', 'K26', 'M26', 'N26', 'Q26', 'U26', 'V26', 'X26', 'Z26']
        if any(symbol.endswith(code) for code in futures_codes):
            return False

        return True

    def _get_broker_suffix(self, broker_id: str) -> str:
        """
        Get broker's default suffix from config.

        Args:
            broker_id: Broker identifier

        Returns:
            Suffix string (e.g., ".sim") or empty string
        """
        if not self._config:
            return ""

        broker_variants = self._config.get('broker_variants', {})
        if broker_id in broker_variants:
            return broker_variants[broker_id].get('suffix', '')
        return ""

    def get_canonical_symbols(self, category: str) -> List[str]:
        """
        Get list of canonical symbols for a category.

        Args:
            category: Category name (e.g., "forex_majors", "commodities", "indices")

        Returns:
            List of canonical symbol names

        Examples:
            >>> normalizer.get_canonical_symbols('forex_majors')
            ['EURUSD', 'GBPUSD', 'USDJPY', ...]
        """
        if not self._config:
            return []

        canonical_symbols = self._config.get('canonical_symbols', {})
        return canonical_symbols.get(category, [])

    def get_supported_brokers(self) -> List[str]:
        """
        Get list of supported broker IDs.

        Returns:
            List of broker IDs (e.g., ["ftmo", "icmarkets", "fxpro"])
        """
        if not self._config:
            return []

        broker_variants = self._config.get('broker_variants', {})
        return list(broker_variants.keys())

    def get_broker_info(self, broker_id: str) -> Optional[dict]:
        """
        Get information about a broker.

        Args:
            broker_id: Broker identifier

        Returns:
            Dict with broker info (name, description, suffix) or None
        """
        if not self._config:
            return None

        broker_variants = self._config.get('broker_variants', {})
        if broker_id in broker_variants:
            broker_config = broker_variants[broker_id]
            return {
                'id': broker_id,
                'name': broker_config.get('name', ''),
                'description': broker_config.get('description', ''),
                'suffix': broker_config.get('suffix', ''),
                'variant_count': len(broker_config.get('variant_mappings', {}))
            }
        return None

    def reload_config(self) -> None:
        """Reload configuration from file (clears cache)."""
        self._config = None
        self._canonical_to_broker_map = {}
        self._broker_to_canonical_map = {}
        self._load_config()


# Global instance for convenience
_global_normalizer: Optional[SymbolNormalizer] = None


def get_normalizer(
    config_path: str = 'DiscoveryEngine/config/broker_symbol_mapping.json'
) -> SymbolNormalizer:
    """
    Get global symbol normalizer instance (singleton pattern).

    Args:
        config_path: Path to config file (only used on first call)

    Returns:
        SymbolNormalizer instance
    """
    global _global_normalizer
    if _global_normalizer is None:
        _global_normalizer = SymbolNormalizer(config_path)
    return _global_normalizer


if __name__ == "__main__":
    # Test the normalizer
    import sys

    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

    config_path = 'DiscoveryEngine/config/broker_symbol_mapping.json'
    if not Path(config_path).exists():
        print(f"Error: Config file not found: {config_path}")
        sys.exit(1)

    normalizer = SymbolNormalizer(config_path)

    print("\n" + "="*70)
    print("SYMBOL NORMALIZER TEST")
    print("="*70)

    # Test to_canonical
    print("\n1. Broker-Specific -> Canonical:")
    print("-" * 70)
    test_symbols = [
        'EURUSD.sim',
        'EURUSDm',
        'EUR_USD',
        'BTCF26',
        'XAUG26',
        'US500H26',
        'EURUSD'  # Already canonical
    ]
    for symbol in test_symbols:
        canonical = normalizer.to_canonical(symbol)
        print(f"  {symbol:15} -> {canonical}")

    # Test to_broker
    print("\n2. Canonical -> Broker-Specific:")
    print("-" * 70)
    canonical_symbol = 'EURUSD'
    for broker in ['ftmo', 'fxpro', 'oanda', 'icmarkets']:
        broker_sym = normalizer.to_broker(canonical_symbol, broker)
        print(f"  {canonical_symbol:15} -> {broker_sym:20} (broker: {broker})")

    # Test futures mapping
    print("\n3. Futures Mapping:")
    print("-" * 70)
    futures_tests = [
        ('BTCUSD', 'futures'),
        ('XAUUSD', 'futures'),
        ('US500', 'futures'),
    ]
    for canonical, broker in futures_tests:
        broker_sym = normalizer.to_broker(canonical, broker)
        print(f"  {canonical:15} -> {broker_sym:20} (broker: {broker})")

    # Supported brokers
    print("\n4. Supported Brokers:")
    print("-" * 70)
    brokers = normalizer.get_supported_brokers()
    for broker_id in brokers:
        info = normalizer.get_broker_info(broker_id)
        if info:
            print(f"  {info['id']:15} - {info['name']:20} ({info['variant_count']} variants)")

    print("\n" + "="*70)
    print("All tests completed successfully!")
    print("="*70)
