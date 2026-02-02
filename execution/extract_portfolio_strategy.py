"""
Portfolio Strategy Extraction Script
Extracts multi-currency portfolio executor into standalone repository
"""
import shutil
import json
from pathlib import Path
from typing import List, Dict

class PortfolioExtractor:
    """Extracts portfolio strategy into standalone package"""
    
    def __init__(self, source_root: Path, target_root: Path):
        self.source = source_root
        self.target = target_root
        self.manifest = {
            "copied_files": [],
            "created_files": [],
            "dependencies": []
        }
        
    def extract(self):
        """Main extraction workflow"""
        print("[*] Starting Portfolio Strategy Extraction...")
        
        # 1. Create directory structure
        self._create_structure()
        
        # 2. Copy core files
        self._copy_executor()
        self._copy_exposure_manager()
        self._copy_dynamic_strategy()
        self._copy_indicators_library()
        self._copy_mt5_client()
        
        # 3. Copy configuration files
        self._copy_configs()
        
        # 4. Copy deployment scripts
        self._copy_deployment_scripts()
        
        # 5. Generate standalone requirements.txt
        self._generate_requirements()
        
        # 6. Generate README
        self._generate_readme()
        
        # 7. Create __init__.py files
        self._create_init_files()
        
        # 8. Create .gitignore
        self._create_gitignore()
        
        # 9. Save manifest
        self._save_manifest()
        
        print(f"\n[OK] Extraction Complete!")
        print(f"[PKG] Standalone package created at: {self.target}")
        print(f"[FILE] Manifest saved to: {self.target / 'MANIFEST.json'}")
        
    def _create_structure(self):
        """Create directory structure"""
        dirs = [
            self.target,
            self.target / "portfolio",
            self.target / "portfolio" / "core",
            self.target / "portfolio" / "bridge",
            self.target / "portfolio" / "indicators",
            self.target / "portfolio" / "risk",
            self.target / "portfolio" / "strategies",
            self.target / "config",
            self.target / "output",
            self.target / "logs",
            self.target / ".tmp"
        ]
        
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)
            print(f"[DIR] Created: {d.relative_to(self.target.parent)}")
            
    def _copy_executor(self):
        """Copy main portfolio executor"""
        src = self.source / "execution" / "portfolio_executor.py"
        dst = self.target / "portfolio" / "executor.py"
        
        # Read and modify imports
        content = src.read_text(encoding='utf-8')
        
        # Update imports to use new structure
        content = content.replace(
            "from DiscoveryEngine.bridge.mt5_client import MT5Client",
            "from portfolio.bridge.mt5_client import MT5Client"
        )
        content = content.replace(
            "from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy",
            "from portfolio.strategies.dynamic_strategy import DynamicNNFXStrategy"
        )
        content = content.replace(
            "from StrategyFactory.risk.exposure_manager import ExposureManager",
            "from portfolio.risk.exposure_manager import ExposureManager"
        )
        
        # Remove sys.path manipulation (no longer needed)
        lines = content.split('\n')
        filtered = []
        skip_next = False
        for line in lines:
            if 'PROJECT_ROOT' in line or 'sys.path.insert' in line:
                continue
            filtered.append(line)
        content = '\n'.join(filtered)
        
        dst.write_text(content, encoding='utf-8')
        self.manifest["copied_files"].append(str(dst.relative_to(self.target)))
        print(f"[OK] Copied: executor.py")
        
    def _copy_exposure_manager(self):
        """Copy currency exposure manager"""
        src = self.source / "StrategyFactory" / "risk" / "exposure_manager.py"
        dst = self.target / "portfolio" / "risk" / "exposure_manager.py"
        shutil.copy2(src, dst)
        self.manifest["copied_files"].append(str(dst.relative_to(self.target)))
        print(f"[OK] Copied: exposure_manager.py")
        
    def _copy_dynamic_strategy(self):
        """Copy dynamic strategy loader"""
        src = self.source / "StrategyFactory" / "strategies" / "dynamic_strategy.py"
        dst = self.target / "portfolio" / "strategies" / "dynamic_strategy.py"
        
        # Read and modify imports
        content = src.read_text(encoding='utf-8')
        content = content.replace(
            "from indicators_library import IndicatorLibrary",
            "from portfolio.indicators.library import IndicatorLibrary"
        )
        
        # Remove sys.path manipulation
        lines = content.split('\n')
        filtered = [line for line in lines if 'sys.path.insert' not in line and '# Add execution path' not in line]
        content = '\n'.join(filtered)
        
        dst.write_text(content, encoding='utf-8')
        self.manifest["copied_files"].append(str(dst.relative_to(self.target)))
        print(f"[OK] Copied: dynamic_strategy.py")
        
    def _copy_indicators_library(self):
        """Copy indicators library"""
        src = self.source / "DiscoveryEngine" / "indicators" / "library.py"
        dst = self.target / "portfolio" / "indicators" / "library.py"
        shutil.copy2(src, dst)
        self.manifest["copied_files"].append(str(dst.relative_to(self.target)))
        print(f"[OK] Copied: indicators library")
        
    def _copy_mt5_client(self):
        """Copy MT5 client bridge"""
        src = self.source / "DiscoveryEngine" / "bridge" / "mt5_client.py"
        dst = self.target / "portfolio" / "bridge" / "mt5_client.py"
        
        # Read and modify imports
        content = src.read_text(encoding='utf-8')
        content = content.replace(
            "from bridge.socket_client import SocketClient",
            "# SocketClient removed - custom indicators not needed for portfolio executor"
        )
        content = content.replace(
            "from DiscoveryEngine.indicators.library import IndicatorLibrary",
            "from portfolio.indicators.library import IndicatorLibrary"
        )
        
        # Remove SocketClient initialization and usage
        content = content.replace(
            "self.socket_client = SocketClient()",
            "# self.socket_client = SocketClient()  # Not needed"
        )
        content = content.replace(
            "self.socket_client.disconnect()",
            "# self.socket_client.disconnect()  # Not needed"
        )
        
        dst.write_text(content, encoding='utf-8')
        self.manifest["copied_files"].append(str(dst.relative_to(self.target)))
        print(f"[OK] Copied: mt5_client.py")
        
    def _copy_configs(self):
        """Copy configuration files"""
        # Find latest portfolio config
        output_dir = self.source / "output"
        portfolio_configs = list(output_dir.glob("discovery_portfolio_*.json"))
        
        if portfolio_configs:
            latest = max(portfolio_configs, key=lambda p: p.stat().st_mtime)
            dst = self.target / "config" / "portfolio_config.json"
            shutil.copy2(latest, dst)
            self.manifest["copied_files"].append(str(dst.relative_to(self.target)))
            print(f"[OK] Copied: portfolio_config.json (from {latest.name})")
        else:
            print("[WARN] No portfolio config found in output/")
            
    def _copy_deployment_scripts(self):
        """Copy deployment scripts"""
        scripts = [
            ("run_portfolio.ps1", "run_portfolio.ps1"),
            ("setup_vps.ps1", "setup_vps.ps1"),
            ("DEPLOY_README.md", "README_DEPLOY.md")
        ]
        
        for src_name, dst_name in scripts:
            src = self.source / src_name
            if src.exists():
                dst = self.target / dst_name
                shutil.copy2(src, dst)
                self.manifest["copied_files"].append(str(dst.relative_to(self.target)))
                print(f"[OK] Copied: {dst_name}")
                
    def _generate_requirements(self):
        """Generate standalone requirements.txt"""
        requirements = [
            "# Portfolio Strategy Dependencies",
            "MetaTrader5>=5.0.45",
            "pandas>=2.0.0",
            "numpy>=1.24.0",
            "python-dotenv>=1.0.0"
        ]
        
        dst = self.target / "requirements.txt"
        dst.write_text('\n'.join(requirements), encoding='utf-8')
        self.manifest["created_files"].append("requirements.txt")
        self.manifest["dependencies"] = requirements[1:]  # Skip comment
        print(f"[OK] Generated: requirements.txt")
        
    def _generate_readme(self):
        """Generate comprehensive README"""
        readme = """# Multi-Currency Portfolio Strategy

**Standalone Trading System for 23 Forex Pairs**

## 🎯 Overview

This is a **production-ready**, **standalone** multi-currency portfolio executor that:
- Manages 23 forex pairs simultaneously
- Enforces 2% maximum risk per currency
- Dynamically loads optimized indicator combinations per pair
- Runs independently without any external dependencies on MT5-AlgoLab

## 📦 Package Structure

```
portfolio/
├── core/           # Core execution logic
├── bridge/         # MT5 connectivity
├── indicators/     # 42 custom indicators
├── risk/           # Currency exposure manager
├── strategies/     # Dynamic strategy loader
config/             # Portfolio configurations
output/             # Trade logs and results
logs/               # System logs
```

## 🚀 Quick Start

### 1. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 2. Configure MT5
Ensure MetaTrader5 is installed and running.

### 3. Run Portfolio
```powershell
# Paper Trading (Recommended First)
python -m portfolio.executor --config config/portfolio_config.json

# Live Trading (After Verification)
python -m portfolio.executor --config config/portfolio_config.json --live
```

## ⚙️ Configuration

Edit `config/portfolio_config.json` to:
- Adjust risk parameters
- Enable/disable specific pairs
- Modify indicator parameters

## 🔒 Risk Management

- **Currency Exposure**: Max 2% per currency across all trades
- **Position Sizing**: Dynamic based on ATR
- **Stop Loss**: ATR-based (1.5x default)

## 📊 Monitoring

Logs are written to:
- `logs/portfolio_executor.log` - Execution logs
- `output/` - Trade history and performance

## 🛠️ Deployment

For VPS deployment, see `README_DEPLOY.md`.

## 📝 License

Proprietary - AlgoLab Trading System

---

**Generated**: {timestamp}
**Source**: MT5-AlgoLab Discovery Engine
"""
        from datetime import datetime
        readme = readme.format(timestamp=datetime.now().isoformat())
        
        dst = self.target / "README.md"
        dst.write_text(readme, encoding='utf-8')
        self.manifest["created_files"].append("README.md")
        print(f"[OK] Generated: README.md")
        
    def _create_init_files(self):
        """Create __init__.py files for package structure"""
        init_files = [
            self.target / "portfolio" / "__init__.py",
            self.target / "portfolio" / "core" / "__init__.py",
            self.target / "portfolio" / "bridge" / "__init__.py",
            self.target / "portfolio" / "indicators" / "__init__.py",
            self.target / "portfolio" / "risk" / "__init__.py",
            self.target / "portfolio" / "strategies" / "__init__.py",
        ]
        
        for init_file in init_files:
            init_file.write_text('"""Portfolio Strategy Package"""\n', encoding='utf-8')
            self.manifest["created_files"].append(str(init_file.relative_to(self.target)))
            
        print(f"[OK] Created: {len(init_files)} __init__.py files")
        
    def _create_gitignore(self):
        """Create .gitignore file"""
        gitignore = """# System
.tmp/
__pycache__/
*.pyc

# Logs
logs/
*.log
portfolio_executor.log

# Output
output/
"""
        dst = self.target / ".gitignore"
        dst.write_text(gitignore, encoding='utf-8')
        self.manifest["created_files"].append(".gitignore")
        print(f"[OK] Created: .gitignore")
        
    def _save_manifest(self):
        """Save extraction manifest"""
        manifest_path = self.target / "MANIFEST.json"
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(self.manifest, f, indent=2)
        print(f"[OK] Saved: MANIFEST.json")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Extract Portfolio Strategy to Standalone Repo")
    parser.add_argument(
        "--source",
        type=Path,
        default=Path(__file__).parent.parent,
        help="Source directory (MT5-AlgoLab root)"
    )
    parser.add_argument(
        "--target",
        type=Path,
        default=Path(__file__).parent.parent / "production_builds" / "MT5-PortfolioStrategy",
        help="Target directory for standalone package (default: production_builds/MT5-PortfolioStrategy)"
    )
    
    args = parser.parse_args()
    
    extractor = PortfolioExtractor(args.source, args.target)
    extractor.extract()
    
    print("\n" + "="*60)
    print("[SUCCESS] EXTRACTION COMPLETE!")
    print("="*60)
    print(f"\nNext Steps:")
    print(f"1. cd {args.target}")
    print(f"2. pip install -r requirements.txt")
    print(f"3. python -m portfolio.executor --config config/portfolio_config.json")
    print("\n" + "="*60)
