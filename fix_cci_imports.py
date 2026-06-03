import re

file_path = "DiscoveryEngine/indicators/pilot/cci.py"
with open(file_path, "r") as f:
    content = f.read()

content = content.replace("import pandas as pd", "import pandas as pd\nfrom numpy.lib.stride_tricks import sliding_window_view")

with open(file_path, "w") as f:
    f.write(content)
