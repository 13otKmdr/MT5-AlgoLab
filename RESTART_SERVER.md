# Server Restart Required

The web server needs to be restarted to pick up the new JavaScript files.

## Why?

The static file mount was created before the `js/` subdirectory existed. FastAPI's StaticFiles mount needs to be recreated to serve the new files.

## How to Restart

From the project root:
```bash
cd web
python main.py
```

Or using uvicorn directly:
```bash
cd web
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Verification

After restart, verify the files are accessible:
```bash
curl http://localhost:8000/static/js/app.js
curl http://localhost:8000/static/js/discovery.js
```

Should return file contents (not 404).

## Browser Verification

1. Open http://localhost:8000/
2. Open browser console (F12)
3. Verify no 404 errors for JS files
4. Check that form is interactive
5. Select category and timeframe
6. Try clicking "Launch Discovery" button
