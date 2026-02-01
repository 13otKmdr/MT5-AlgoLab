# MetaEditor Compilation Verification Guide

This guide provides step-by-step instructions for verifying that exported MT5 Expert Advisors compile successfully in MetaEditor.

## Prerequisites

- MetaTrader 5 terminal installed
- MetaEditor (included with MT5)
- Exported EA files from `execution/export_strategy_to_mt5.py`

## Quick Verification Steps

### 1. Locate Exported EAs

Exported EAs are located in:
```
output/exported_eas/
```

Each export includes:
- `{Symbol}_{Timeframe}_{Trigger}_EA.mq5` - The Expert Advisor file
- `indicators_library.mqh` - Indicator functions include file
- `nnfx_logic.mqh` - NNFX entry/exit logic include file

### 2. Open EA in MetaEditor

#### Method A: From File Explorer
1. Navigate to `output/exported_eas/`
2. Double-click the `.mq5` file (e.g., `BTCF26_sim_H1_DMI_EA.mq5`)
3. MetaEditor will open automatically

#### Method B: From MetaEditor
1. Open MetaEditor (press F4 in MT5 or run standalone)
2. File → Open → Navigate to `output/exported_eas/`
3. Select the EA file

### 3. Compile the EA

#### Compile Steps
1. With the EA file open in MetaEditor, press **F7** or click **Compile** button
2. Watch the **Toolbox** panel (bottom of MetaEditor)
3. Check for errors and warnings

#### Expected Results

**✅ SUCCESS:**
```
0 error(s), 0 warning(s)
```

Example output:
```
BTCF26_sim_H1_DMI_EA.mq5: 0 error(s), 0 warning(s) in 0.45 sec
```

**❌ COMMON ERRORS:**

| Error | Cause | Solution |
|-------|-------|----------|
| `'indicators_library.mqh' - file not found` | Include file missing | Ensure both `.mqh` files are in same directory as EA |
| `'CalculateDMI' - function not defined` | Indicator function missing | Check `indicators_library.mqh` was copied correctly |
| `semicolon expected` | Syntax error in generated code | Report as bug in export script |
| `variable not defined` | Missing global variable | Report as bug in export script |

### 4. Verify Include Files

After opening the EA, verify the include statements at the top:

```mql5
//--- Include files
#include "indicators_library.mqh"
#include "nnfx_logic.mqh"
```

**Critical:** Both `.mqh` files must be in the **same directory** as the `.mq5` EA file.

### 5. Check Navigator Panel

After successful compilation:
1. Open MT5 terminal
2. Press **Ctrl+N** to open Navigator panel
3. Expand **Expert Advisors** section
4. Your EA should appear in the list

### 6. EA Properties Verification

Right-click the EA in Navigator → Properties:

**Common Tab:**
- Name: `{Symbol}_{Timeframe}_{Trigger}_EA`
- Author: "MT5-AlgoLab Discovery"
- Version: "1.00"

**Inputs Tab:**
Verify all input parameters are present:
- `InpRiskPercent` (default: 2.0)
- `InpATRMultiplier` (default: 1.5)
- `InpATRPeriod` (default: 14)
- `InpMaxHoldBars` (default: 200)
- `InpEnableBreakeven` (default: true)
- `InpPartialClose` (default: true)
- Indicator-specific parameters (e.g., `InpTriggerPeriod`, `InpConfirmationPeriod`)
- `InpMagicNumber` (unique for each strategy)

## Manual Testing (Optional)

### Test in Strategy Tester

1. In MT5, press **Ctrl+R** to open Strategy Tester
2. Select your EA from the dropdown
3. Select symbol and timeframe
4. Choose "Every tick" or "Open prices only" model
5. Click **Start**
6. Verify EA runs without errors in the Journal log

### Test on Chart (Demo Account Only!)

⚠️ **WARNING:** Never test on live account without thorough backtesting first!

1. Open chart for the symbol (e.g., BTCF26.sim)
2. Drag EA from Navigator onto chart
3. In the "Common" tab:
   - ✅ Check "Allow live trading"
   - ✅ Check "Allow DLL imports"
4. In the "Inputs" tab, review parameters
5. Click **OK**
6. Check Experts log (bottom of MT5) for initialization message:
   ```
   BTCF26_sim_H1_DMI_EA initialized successfully
   Risk per trade: 2.0%
   ATR multiplier: 1.5
   ```

## Troubleshooting

### Issue: Include files not found

**Symptoms:**
```
'indicators_library.mqh' - file not found
'nnfx_logic.mqh' - file not found
```

**Solution:**
```bash
# Re-run export script with --output flag
python execution/export_strategy_to_mt5.py \
  --input StrategyFactory/candidates/discovery_candidates_crypto_H1.json \
  --output output/exported_eas/
```

The script now automatically copies include files to the output directory.

### Issue: Compilation warnings

**Minor Warnings (can be ignored):**
- `unused variable` - Not critical, EA will still function
- `possible loss of data` - Type conversion, usually safe

**Critical Warnings (must fix):**
- `declaration of 'X' hides local variable` - Name conflict
- `not all control paths return a value` - Missing return statement

### Issue: EA initializes but doesn't trade

**Check:**
1. AutoTrading button is enabled (top right of MT5, should be GREEN)
2. "Allow algo trading" is enabled in Tools → Options → Expert Advisors
3. Journal log shows no errors
4. Indicator buffers are initialized (no "buffer is empty" errors)

## Verification Checklist

Before marking subtask-5-2 as complete, verify:

- [ ] EA file (.mq5) exists in output/exported_eas/
- [ ] Both include files (.mqh) are in same directory
- [ ] EA opens in MetaEditor without errors
- [ ] Compilation completes with **0 errors, 0 warnings**
- [ ] All input parameters visible in Properties → Inputs
- [ ] EA appears in Navigator panel after compilation
- [ ] No missing function errors
- [ ] No syntax errors

## Sample Test Strategy

For manual verification, use the pre-exported strategy:

```bash
# Location
output/exported_eas/BTCF26_sim_H1_DMI_EA.mq5

# Strategy Configuration
Symbol: BTCF26.sim
Timeframe: H1
Trigger: DMI (period 30)
Confirmation: CMF (period 40)
Baseline: SMA (period 50)
Volume: MFI (period 14)
Exit: None (SL/TP/max hold only)
```

## Expected File Sizes

After export, verify file sizes are approximately:
- `.mq5` EA file: 18-20 KB
- `indicators_library.mqh`: 48-52 KB
- `nnfx_logic.mqh`: 15-17 KB

## Next Steps

After successful compilation verification:
1. Proceed to **subtask-5-3**: Run signal comparison on sample strategies
2. Use `execution/verify_mt5_signals.py` to compare Python vs MQL5 signals
3. Verify ≥95% signal match rate across multiple strategies

## Contact & Support

If you encounter compilation errors that aren't covered in this guide:
1. Document the exact error message
2. Note the strategy configuration (symbol, timeframe, indicators)
3. Check the EA file for obvious syntax issues
4. Report the issue in build-progress.txt with details

---

**Last Updated:** 2026-02-01
**Related Files:**
- `execution/export_strategy_to_mt5.py` - Export script
- `templates/mql5/ea_template.mq5` - EA template
- `templates/mql5/indicators_library.mqh` - Indicator library
- `templates/mql5/nnfx_logic.mqh` - NNFX logic
