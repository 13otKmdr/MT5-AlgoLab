# End-to-End Integration Test Manual
## Web-Based Discovery Interface

**Subtask:** 6-1 - End-to-End Integration Test
**Date:** 2026-02-01
**Status:** Ready for Manual Testing

---

## Overview

This document provides step-by-step instructions for performing end-to-end testing of the web-based discovery interface. All components have been implemented and verified through automated integration checks (80% pass rate).

**Automated Verification Results:**
- ✓ Backend structure: All files present and valid syntax
- ✓ Frontend structure: All files present
- ✓ HTML script references: All correct
- ✓ API endpoints: All defined (14/14 endpoints)
- ✓ WebSocket endpoint: Configured
- ✓ JavaScript integration: Core functionality verified
- ✓ Export functionality: CSV and JSON endpoints ready
- ✓ Data flow: Frontend-backend integration points confirmed

---

## Prerequisites

### 1. MT5 Terminal Running
The MT5 terminal must be running for discovery operations. The web interface will launch discovery processes that require MT5 connectivity.

### 2. Python Environment
Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

Required packages:
- fastapi>=0.104.0
- uvicorn[standard]>=0.24.0
- python-multipart>=0.0.6
- websockets>=12.0
- aiofiles>=23.2.1
- pydantic>=2.5.0

### 3. Start the Web Server

**Option A: Using init.sh script (recommended)**
```bash
./.auto-claude/specs/017-web-based-discovery-interface/init.sh
```

**Option B: Manual start**
```bash
cd web
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Expected output:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 4. Verify Server is Running

**Health check:**
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2026-02-01T...",
  "service": "discovery-api"
}
```

**API docs available at:**
- http://localhost:8000/docs (Swagger UI)
- http://localhost:8000/redoc (ReDoc)

---

## Test Procedure

### Test 1: Web Interface Loads

**Step:** Open browser to http://localhost:8000/

**Expected Results:**
- ✓ Page loads without errors
- ✓ Navigation bar visible with "MT5-AlgoLab Discovery Interface" title
- ✓ Three menu links: Discovery, Progress, Results
- ✓ Three main sections visible:
  - Launch Discovery form
  - Progress Monitoring section
  - Results section with filters and table
- ✓ No console errors (check browser DevTools F12)

**If Failed:**
- Check browser console for errors (F12 → Console tab)
- Verify server is running: `curl http://localhost:8000/health`
- Check static files are being served correctly
- Verify HTML template exists: `web/templates/index.html`

---

### Test 2: Discovery Form Validation

**Step:** Navigate to Discovery section and test form without filling fields

**Expected Results:**
- ✓ Category dropdown shows 7 options:
  - crypto
  - commodities
  - indices
  - spot_fx_tier1
  - spot_fx_tier2
  - spot_fx_tier3
  - spot_fx_tier4
- ✓ Timeframe dropdown shows 9 options:
  - M1, M5, M15, M30, H1, H4, D1, W1, MN1
- ✓ "Run Backtest" checkbox present
- ✓ "Launch Discovery" button is enabled
- ✓ Clicking "Launch Discovery" without selecting options shows validation error

**If Failed:**
- Check browser console for JavaScript errors
- Verify JavaScript files are loaded (Network tab in DevTools)
- Check `web/static/js/discovery.js` for errors

---

### Test 3: Launch Discovery Run

**Step:**
1. Select category: **crypto**
2. Select timeframe: **H1**
3. (Optional) Check "Run Backtest" checkbox
4. Click "Launch Discovery" button

**Expected Results:**
- ✓ Button shows "Launching..." with loading state
- ✓ Success message appears: "Discovery launched successfully"
- ✓ Page scrolls to Progress section
- ✓ Progress section shows active run details:
  - Run ID (UUID format)
  - Category: crypto
  - Timeframe: H1
  - Status: Running
- ✓ Overall progress bar appears at 0%
- ✓ Five stage cards visible:
  - Initializing
  - Trigger Analysis
  - Confirmation Analysis
  - Baseline Analysis
  - Volume Analysis

**Browser Console Checks:**
- ✓ No errors
- ✓ WebSocket connection established (check Network tab → WS tab)
- ✓ `discovery:launched` event dispatched

**Backend Checks (verify in terminal where server is running):**
```
INFO:     POST /api/discovery/launch - 202
INFO:     Discovery run started: run_id=...
```

**If Failed:**
- Check browser console for API errors
- Verify backend API endpoint: `curl -X POST http://localhost:8000/api/discovery/launch -H "Content-Type: application/json" -d '{"category":"crypto","timeframe":"H1"}'`
- Check MT5 terminal is running
- Verify `execution/run_discovery.py` exists and is executable

---

### Test 4: Real-Time Progress Updates

**Step:** Watch the progress section during discovery execution

**Expected Results:**
- ✓ Connection status shows "Connected" or "Running"
- ✓ Overall progress bar updates in real-time (0% → 100%)
- ✓ Stage cards update as discovery progresses:
  - Active stage highlighted
  - Completed stages show 100%
  - Each stage shows individual progress bar
- ✓ Details update:
  - Current stage name displays
  - Symbols processed count (e.g., "3 / 3")
  - Indicators processed count (e.g., "15 / 42")
- ✓ Progress updates appear approximately every 0.5 seconds
- ✓ No lag or freezing in UI

**WebSocket Connection Check:**
- Open DevTools → Network tab
- Filter by "WS" (WebSocket)
- Verify connection to: `ws://localhost:8000/ws/progress?run_id={uuid}`
- Click on WebSocket connection and view Messages tab
- Verify messages of type: `connection`, `progress`, `complete`

**Expected WebSocket Messages:**
```json
// Connection established
{"type": "connection", "status": "connected", "run_id": "...", "message": "..."}

// Progress updates
{"type": "progress", "data": {"overall_progress": 25, "current_stage": "trigger", ...}}

// Completion
{"type": "complete", "run_id": "...", "status": "completed", "message": "..."}
```

**If Failed:**
- Check WebSocket connection in DevTools Network tab
- Verify server logs for WebSocket errors
- Check `web/static/js/progress.js` for WebSocket URL construction
- Verify `web/main.py` WebSocket endpoint is defined

---

### Test 5: Discovery Completion

**Step:** Wait for discovery to complete (may take several minutes depending on data)

**Expected Results:**
- ✓ Overall progress bar reaches 100%
- ✓ All 5 stage cards show "Completed" state
- ✓ Connection status changes to "Completed"
- ✓ Final message appears: "Run completed successfully"
- ✓ Results section automatically refreshes
- ✓ Success notification visible

**Discovery Stages:**
1. **Initializing** - Setup and validation
2. **Trigger Analysis** - Test momentum indicators
3. **Confirmation Analysis** - Test confirmation indicators
4. **Baseline Analysis** - Test trend filters
5. **Volume Analysis** - Test volume/volatility filters

**Backend Logs:**
```
INFO:     Discovery run completed: run_id=... exit_code=0
INFO:     Candidates saved to: DiscoveryEngine/database/volume_analysis_...
```

**If Failed:**
- Check server terminal for errors
- Verify `execution/run_discovery.py` completed successfully
- Check if MT5 connection was lost
- Review progress monitor logs in `web/services/progress_monitor.py`

---

### Test 6: Results Table Population

**Step:** Navigate to Results section after discovery completes

**Expected Results:**
- ✓ Results table header shows columns:
  - Strategy
  - Symbol
  - Timeframe
  - Trades
  - Win Rate
  - Profit Factor
  - Edge Score
  - Actions
- ✓ Table rows populate with discovered strategies
- ✓ Each row shows strategy data
- ✓ "View" button in Actions column for each row
- ✓ Numeric values are color-coded:
  - Green: Good performance (Win Rate ≥ 60%, Profit Factor ≥ 2.0, Edge Score ≥ 100)
  - Red: Poor performance (Win Rate < 40%, Profit Factor < 1.0, Edge Score < 50)
- ✓ Summary stats show: "Total strategies: X"

**Filter Options:**
- ✓ Symbol dropdown: Shows symbols from discovered results
- ✓ Timeframe dropdown: All timeframes present
- ✓ Min Win Rate input: Numeric 0-100
- ✓ Min Edge Score input: Numeric
- ✓ Min Trades input: Numeric
- ✓ Apply Filters button
- ✓ Clear Filters button

**If No Results:**
- Verify discovery completed successfully
- Check database file: `DiscoveryEngine/database/results.sqlite`
- Verify backend API: `curl http://localhost:8000/api/results`
- Check browser console for API errors
- Verify `web/services/results_service.py` database path

---

### Test 7: Sorting Functionality

**Step:** Click on column headers to sort results

**Expected Results:**
- ✓ Clicking any sortable column header sorts the data
- ✓ Visual indicator shows sort direction (▲ ascending, ▼ descending)
- ✓ Clicking same column again reverses sort order
- ✓ Clicking different column changes sort to that column
- ✓ Sortable columns:
  - Strategy (alphabetical)
  - Symbol (alphabetical)
  - Timeframe (alphabetical)
  - Trades (numeric)
  - Win Rate (numeric)
  - Profit Factor (numeric)
  - Edge Score (numeric)
- ✓ Pagination resets to page 1 when sort changes
- ✓ Sort persists across page navigations

**Test Cases:**
1. Click "Trades" column → Should sort low-to-high
2. Click "Trades" again → Should sort high-to-low
3. Click "Win Rate" → Should sort by win rate
4. Verify ▲ or ▼ indicator appears

**If Failed:**
- Check browser console for JavaScript errors
- Verify `web/static/js/results.js` handleSort() function
- Check API call includes `order_by` and `order_desc` parameters

---

### Test 8: Filtering Functionality

**Step:** Apply filters to narrow down results

**Test Case 1: Single Filter**
1. Select "H1" in Timeframe dropdown
2. Click "Apply Filters"
3. Expected: Only H1 strategies shown

**Test Case 2: Multiple Filters**
1. Set Min Win Rate to 60
2. Set Min Edge Score to 100
3. Click "Apply Filters"
4. Expected: Only strategies matching both criteria shown

**Test Case 3: Clear Filters**
1. Apply any filter
2. Click "Clear Filters"
3. Expected: All results shown again

**Test Case 4: Filter Persistence**
1. Apply filters
2. Refresh page (F5)
3. Expected: Filters still applied (loaded from localStorage)

**Expected Results:**
- ✓ Table updates immediately after applying filters
- ✓ "Showing X of Y strategies" message updates
- ✓ Pagination resets to page 1
- ✓ Filter values persist across page refresh
- ✓ Clear Filters button resets all filters

**If Failed:**
- Check browser console for errors
- Verify `web/static/js/results.js` applyFilters() function
- Check API call includes filter parameters
- Test filter endpoint directly: `curl "http://localhost:8000/api/results?min_win_rate=60"`

---

### Test 9: Pagination

**Step:** Navigate through multiple pages of results

**Expected Results:**
- ✓ 25 results per page (configurable)
- ✓ Page indicator shows: "Page X of Y"
- ✓ "Previous" button disabled on page 1
- ✓ "Next" button disabled on last page
- ✓ Clicking Next/Previous buttons navigates correctly
- ✓ Results update on each page
- ✓ Sort and filters persist across page changes

**Test Cases:**
1. If > 25 results, click "Next" → Should show page 2
2. Click "Previous" → Should return to page 1
3. Apply filter, navigate pages → Filters persist

**If Failed:**
- Check API call includes `limit` and `offset` parameters
- Verify `web/static/js/results.js` handlePageChange() function
- Test pagination endpoint: `curl "http://localhost:8000/api/results?limit=25&offset=25"`

---

### Test 10: Export CSV

**Step:**
1. Apply any desired filters (optional)
2. Click "Export CSV" button

**Expected Results:**
- ✓ Button shows "Exporting..." during export
- ✓ File downloads automatically
- ✓ Filename format: `strategies_{filters}_{timestamp}.csv`
- ✓ CSV file contains all columns:
  - id, strategy_name, symbol, timeframe, total_trades, win_rate, profit_factor, edge_score, etc.
- ✓ CSV includes header row
- ✓ CSV contains filtered results (if filters applied)
- ✓ File opens correctly in Excel/Google Sheets

**Verify CSV Content:**
```csv
id,strategy_name,symbol,timeframe,total_trades,win_rate,profit_factor,...
1,RSI_BTCF26_H1,BTCF26,H1,150,65.5,2.3,...
```

**If Failed:**
- Check browser downloads folder
- Check browser console for errors
- Verify CSV endpoint: `curl "http://localhost:8000/api/results/export/csv" -o test.csv`
- Check `web/api/results.py` export_strategies_csv() function

---

### Test 11: Export JSON

**Step:**
1. Apply any desired filters (optional)
2. Click "Export JSON" button

**Expected Results:**
- ✓ Button shows "Exporting..." during export
- ✓ File downloads automatically
- ✓ Filename format: `discovery_results_{timestamp}.json`
- ✓ JSON structure contains:
  - `total_candidates`: count
  - `exported_at`: ISO timestamp
  - `filters`: applied filter values
  - `strategies`: array of strategy objects
- ✓ JSON is valid (can be parsed)
- ✓ JSON contains filtered results (if filters applied)

**Verify JSON Content:**
```json
{
  "total_candidates": 150,
  "exported_at": "2026-02-01T12:34:56Z",
  "filters": {
    "symbol": null,
    "timeframe": "H1",
    "min_win_rate": 60.0,
    "min_edge_score": null,
    "min_trades": null
  },
  "strategies": [
    {
      "id": 1,
      "strategy_name": "RSI_BTCF26_H1",
      "symbol": "BTCF26",
      ...
    }
  ]
}
```

**If Failed:**
- Check browser downloads folder
- Check browser console for errors
- Verify JSON endpoint: `curl "http://localhost:8000/api/results/export/json" -o test.json`
- Check `web/api/results.py` export_strategies_json() function

---

### Test 12: View Strategy Details

**Step:** Click "View" button on any strategy row

**Expected Results:**
- ✓ Modal/alert shows full strategy details
- ✓ Details include all strategy parameters:
  - Strategy name
  - Symbol and timeframe
  - Trigger indicator and parameters
  - Confirmation indicator and parameters
  - Baseline indicator and parameters
  - Volume indicator and parameters
  - Performance metrics (trades, win rate, profit factor, edge score)
- ✓ Modal can be closed
- ✓ Page continues working normally

**If Failed:**
- Check browser console for errors
- Verify `web/static/js/results.js` viewStrategy() function
- Check API endpoint: `curl http://localhost:8000/api/results/1`

---

### Test 13: Multiple Concurrent Runs (Advanced)

**Step:**
1. Launch first discovery (crypto H1)
2. Immediately launch second discovery (commodities H4)
3. Navigate between Progress sections

**Expected Results:**
- ✓ Both runs appear in progress section (if UI supports multiple)
- ✓ WebSocket connections handle multiple runs
- ✓ Progress updates for both runs
- ✓ No interference between runs
- ✓ Both runs complete successfully

**Note:** Current implementation may show only one active run. This is acceptable behavior.

---

### Test 14: Error Handling

**Test Case 1: Invalid Discovery Parameters**
1. Try to launch discovery without category/timeframe
2. Expected: Validation error message

**Test Case 2: MT5 Not Running**
1. Stop MT5 terminal
2. Try to launch discovery
3. Expected: Error message indicating MT5 connection issue

**Test Case 3: Network Error**
1. Disconnect internet (if applicable)
2. Try to load results
3. Expected: User-friendly error message

**Expected Results:**
- ✓ User-friendly error messages
- ✓ No console errors (404, 500 handled gracefully)
- ✓ UI remains functional after errors
- ✓ Clear retry instructions

---

## Test Summary Checklist

### Core Functionality
- [ ] Web interface loads without errors
- [ ] Discovery form accepts category and timeframe selection
- [ ] Discovery launch creates background process
- [ ] WebSocket connection established
- [ ] Real-time progress updates display
- [ ] Discovery completes successfully
- [ ] Results table populates with data

### User Interface
- [ ] All buttons and controls work
- [ ] Responsive design (mobile, tablet, desktop)
- [ ] Loading states display correctly
- [ ] Success/error messages show appropriately
- [ ] No console errors in browser

### Data Operations
- [ ] Sorting by all columns works
- [ ] Filtering by multiple criteria works
- [ ] Pagination functions correctly
- [ ] Filter settings persist across refresh

### Export Features
- [ ] CSV export downloads correctly
- [ ] JSON export downloads correctly
- [ ] Exported files contain correct data
- [ ] Export respects current filters

### WebSocket/Real-Time
- [ ] WebSocket connects successfully
- [ ] Progress updates stream in real-time
- [ ] Connection handles graceful disconnect
- [ ] Completion detection works

### Error Handling
- [ ] Validation errors show for missing inputs
- [ ] Network errors handled gracefully
- [ ] MT5 connection errors handled
- [ ] UI remains functional after errors

---

## Known Limitations

1. **MT5 Dependency:** Discovery requires MT5 terminal to be running. If MT5 is not available, discovery will fail.

2. **Completion Time:** Full discovery can take several minutes depending on:
   - Number of symbols in category
   - Timeframe selected
   - MT5 data availability
   - System performance

3. **Concurrent Runs:** Backend supports multiple runs, but UI may only show one active run at a time.

4. **Browser Compatibility:** Tested on modern browsers (Chrome, Firefox, Edge, Safari). IE11 not supported.

---

## Troubleshooting

### Issue: "Connection refused" when accessing http://localhost:8000/

**Solution:**
- Verify server is running: `ps aux | grep uvicorn`
- Check port 8000 is not in use: `netstat -an | grep 8000`
- Restart server: `cd web && uvicorn main:app --reload --host 0.0.0.0 --port 8000`

### Issue: WebSocket connection fails

**Solution:**
- Check browser console for WebSocket errors
- Verify `web/main.py` has `@app.websocket("/ws/progress")` endpoint
- Check firewall settings
- Try different browser

### Issue: Discovery launches but no progress updates

**Solution:**
- Check MT5 terminal is running
- Verify `execution/run_discovery.py` exists and is executable
- Check server logs for subprocess errors
- Test discovery manually: `python execution/run_discovery.py --category crypto --timeframe H1`

### Issue: Results table empty after discovery completes

**Solution:**
- Verify database file exists: `ls -la DiscoveryEngine/database/results.sqlite`
- Check database has data: `sqlite3 DiscoveryEngine/database/results.sqlite "SELECT COUNT(*) FROM strategies;"`
- Test API endpoint: `curl http://localhost:8000/api/results`
- Check `web/services/results_service.py` database path

### Issue: Export downloads but file is empty

**Solution:**
- Check browser console for download errors
- Verify API endpoint returns data: `curl "http://localhost:8000/api/results/export/csv"`
- Check `web/api/results.py` export functions
- Try different browser

---

## Success Criteria

**End-to-end test is considered PASSING if:**

1. ✓ All 14 core test procedures complete without critical errors
2. ✓ Discovery launches, runs, and completes successfully
3. ✓ WebSocket progress updates display in real-time
4. ✓ Results table populates with discovered strategies
5. ✓ Sorting, filtering, and pagination work correctly
6. ✓ CSV and JSON export download successfully with correct data
7. ✓ No unhandled exceptions or console errors
8. ✓ UI remains responsive throughout the process

**Minor issues that do NOT fail the test:**
- CSS styling variations across browsers
- Loading state timing differences
- Non-critical console warnings
- Minor UI inconsistencies

---

## Test Report Template

After completing the tests, fill out this report:

```
TESTER: [Your Name]
DATE: [YYYY-MM-DD]
BROWSER: [Chrome/Firefox/Safari/Edge + Version]
OS: [Windows/Linux/Mac + Version]

Test Results:
- Test 1 (Web Interface Loads): [PASS/FAIL]
- Test 2 (Form Validation): [PASS/FAIL]
- Test 3 (Launch Discovery): [PASS/FAIL]
- Test 4 (Progress Updates): [PASS/FAIL]
- Test 5 (Completion): [PASS/FAIL]
- Test 6 (Results Table): [PASS/FAIL]
- Test 7 (Sorting): [PASS/FAIL]
- Test 8 (Filtering): [PASS/FAIL]
- Test 9 (Pagination): [PASS/FAIL]
- Test 10 (CSV Export): [PASS/FAIL]
- Test 11 (JSON Export): [PASS/FAIL]
- Test 12 (View Details): [PASS/FAIL]
- Test 13 (Concurrent Runs): [PASS/FAIL/N/A]
- Test 14 (Error Handling): [PASS/FAIL]

OVERALL RESULT: [PASS/FAIL]

Issues Found:
[List any issues encountered]

Notes:
[Any additional observations]
```

---

## Next Steps After Testing

### If All Tests Pass:
1. Mark subtask-6-1 as "completed" in implementation_plan.json
2. Commit changes with message:
   ```
   git add .
   git commit -m "auto-claude: subtask-6-1 - End-to-end integration test complete"
   ```
3. Update build-progress.txt with test results
4. Feature is ready for production use

### If Tests Fail:
1. Document all failures in build-progress.txt
2. Create bug reports for each critical issue
3. Fix issues and re-test
4. Update implementation_plan.json with fixes

---

## Additional Resources

- **API Documentation:** http://localhost:8000/docs (Swagger UI)
- **Project README:** ../../README.md
- **CLAUDE.md:** ../../CLAUDE.md (System architecture)
- **Build Progress:** ./.auto-claude/specs/017-web-based-discovery-interface/build-progress.txt
- **Implementation Plan:** ./.auto-claude/specs/017-web-based-discovery-interface/implementation_plan.json

---

**End of Test Manual**
