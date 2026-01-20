# 🟢 STATUS
**Focus**: Deployment (Standalone Package)
**Mode**: DONE

## 📋 Queue
- [ ] **Transfer**: Copy `production_builds/MT5-PortfolioStrategy` to your VPS.
- [ ] **Install**: Run `setup_vps.ps1` inside that folder.
- [ ] **Run**: Execute `run_portfolio.ps1 -Live`.

## ✅ Done
- [x] **Extraction**: Created independently executable `MT5-PortfolioStrategy` repo.
- [x] **Packaging**: Consolidated all dependencies (Indicators, Risk, Bridge).
- [x] **Moved**: Placed in `production_builds/` for release management.

## 📦 Standalone Package
Located at: `production_builds/MT5-PortfolioStrategy`
- `portfolio/` (Core logic)
- `config/` (Strategies)
- `requirements.txt` (Minimal deps)
- `run_portfolio.ps1` (One-click launch)

## 📊 Performance Target
- **Pairs**: 23 Active
- **Est. Edge**: >1.20 per pair
- **Risk**: 2% Max per Currency