"""
Universe configuration system
Allows easy switching between different stock universes (Nifty 200, Nifty Midcap 150, etc.)
"""

import sys
import os

# Add the universes directory to the path
UNIVERSES_DIR = os.path.join(os.path.dirname(__file__), 'universes')

class UniverseConfig:
    """
    Configuration for a stock universe
    """
    def __init__(self, name, module_path):
        """
        Args:
            name: Human-readable name (e.g., "NIFTY 200")
            module_path: Path to the universe module (e.g., "nifty200")
        """
        self.name = name
        self.module_path = module_path
        self.universe_dir = os.path.join(UNIVERSES_DIR, module_path)
        
        # Add universe directory to path for imports
        if self.universe_dir not in sys.path:
            sys.path.insert(0, self.universe_dir)
    
    def get_symbols(self):
        """
        Import and return the list of symbols for this universe
        """
        try:
            # Dynamic import based on universe
            if self.module_path == 'nifty200':
                from nifty200_constituents import get_nifty200_symbols
                return get_nifty200_symbols()
            elif self.module_path == 'nifty150midcap':
                from nifty150midcap_constituents import get_nifty150midcap_symbols
                return get_nifty150midcap_symbols()
            else:
                raise ValueError(f"Unknown universe: {self.module_path}")
        except ImportError as e:
            raise ImportError(f"Could not import symbols for {self.name}: {e}")
    
    def get_data_files(self):
        """
        Returns the standard file paths for this universe's data
        """
        universe_key = self.module_path.replace('nifty', 'nifty')  # Keep consistent naming
        
        return {
            'raw': f'data/raw/{universe_key}_daily.parquet',
            'clean': f'data/clean/{universe_key}_clean.parquet'
        }


# Available universes
UNIVERSES = {
    'nifty200': UniverseConfig('NIFTY 200', 'nifty200'),
    'nifty150midcap': UniverseConfig('NIFTY Midcap 150', 'nifty150midcap'),
}

# Default universe
DEFAULT_UNIVERSE = 'nifty200'


def get_universe(universe_name=None):
    """
    Get a universe configuration
    
    Args:
        universe_name: Name of the universe (e.g., 'nifty200', 'nifty150midcap')
                      If None, returns default universe
    
    Returns:
        UniverseConfig object
    """
    if universe_name is None:
        universe_name = DEFAULT_UNIVERSE
    
    if universe_name not in UNIVERSES:
        available = ', '.join(UNIVERSES.keys())
        raise ValueError(f"Unknown universe '{universe_name}'. Available: {available}")
    
    return UNIVERSES[universe_name]


def list_universes():
    """
    Print all available universes
    """
    print("\nAvailable Stock Universes:")
    print("=" * 60)
    for key, config in UNIVERSES.items():
        default_marker = " (default)" if key == DEFAULT_UNIVERSE else ""
        print(f"  {key}: {config.name}{default_marker}")
    print("=" * 60)


if __name__ == "__main__":
    # Test the configuration
    list_universes()
    
    print("\nTesting NIFTY 200:")
    nifty200 = get_universe('nifty200')
    symbols = nifty200.get_symbols()
    print(f"  Found {len(symbols)} symbols")
    print(f"  Files: {nifty200.get_data_files()}")
    
    print("\nTesting NIFTY Midcap 150:")
    midcap = get_universe('nifty150midcap')
    symbols = midcap.get_symbols()
    print(f"  Found {len(symbols)} symbols")
    print(f"  Files: {midcap.get_data_files()}")
