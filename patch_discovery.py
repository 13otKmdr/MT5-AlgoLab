with open("web/api/discovery.py", 'r') as f:
    content = f.read()

import re

# Replace generic exception catching with RuntimeError handle plus safe Exception handle
search_pattern = r"    except Exception as e:\n        # Unexpected errors\n        logger.error\(f\"Unexpected error launching discovery: \{e\}\", exc_info=True\)\n        raise HTTPException\(\n            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,\n            detail=f\"Failed to launch discovery: \{str\(e\)\}\"\n        \)"

replacement = """    except RuntimeError as e:
        # Rate limit/Concurrency
        logger.warning(f"Concurrency limit reached: {e}")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e)
        )

    except Exception as e:
        # Unexpected errors
        logger.error(f"Unexpected error launching discovery: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to launch discovery. An unexpected error occurred."
        )"""

content = re.sub(search_pattern, replacement, content)

with open("web/api/discovery.py", 'w') as f:
    f.write(content)
