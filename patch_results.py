import re

with open("web/api/results.py", "r") as f:
    content = f.read()

content = re.sub(
    r'detail=f"Failed to (.*?): \{str\(e\)\}"',
    r'detail="Failed to \1. An unexpected error occurred."',
    content
)

with open("web/api/results.py", "w") as f:
    f.write(content)
