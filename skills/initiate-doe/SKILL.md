---
name: initiate-doe
description: Initialize the DOE architecture for MT5-PortfolioStrategy on VPS
---

# Initiate DOE Skill

Use this skill to set up the DOE (Directives-Orchestration-Execution) architecture for the MT5-PortfolioStrategy package on a VPS.

## Prerequisites
- VPS has Python 3.10+ installed
- MT5-PortfolioStrategy folder is deployed to VPS
- MetaTrader 5 is installed and configured

## Steps

### 1. Navigate to Project Directory

```powershell
cd C:\AlgoLab\MT5-PortfolioStrategy
```

### 2. Create DOE Directory Structure

```powershell
mkdir -Force directives, execution, .tmp, output, logs
```

### 3. Install Python Dependencies

```powershell
pip install -r requirements.txt
```

### 4. Run Health Check

```powershell
python execution/health_check.py
```

## DOE Architecture

### D - Directives (`directives/*.md`)
SOPs for portfolio management, trade execution, and error handling.

### O - Orchestration (You)
- Monitor portfolio health
- Execute trades via `execution/` scripts
- Handle errors with self-annealing

### E - Execution (`execution/*.py`)
All trade logic runs through deterministic Python scripts.

## Key Commands

### Start Portfolio (Paper)
```powershell
python -m portfolio.executor --config config/portfolio_config.json
```

### Start Portfolio (Live)
```powershell
python -m portfolio.executor --config config/portfolio_config.json --live
```

### Health Check
```powershell
python execution/health_check.py
```
