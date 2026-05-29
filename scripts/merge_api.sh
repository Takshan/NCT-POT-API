#!/bin/bash
# merge_api.sh - Merge bulk export extension into main API file
# ==============================================================

echo "Merging bulk export functionality into nct_pot_api.py..."

# Check if files exist
if [ ! -f "nct_pot_api.py" ]; then
    echo "Error: nct_pot_api.py not found!"
    exit 1
fi

if [ ! -f "bulk_export_extension.py" ]; then
    echo "Error: bulk_export_extension.py not found!"
    exit 1
fi

# Create backup
cp nct_pot_api.py nct_pot_api.py.bak

# Find the line with "if __name__ == "__main__":" and insert before it
# We'll append the bulk export code before the main block
python3 << 'PYEOF'
import re

with open("nct_pot_api.py", "r") as f:
    main_content = f.read()

with open("bulk_export_extension.py", "r") as f:
    extension = f.read()

# Find the position to insert (before "if __name__ == '__main__':")
insert_marker = 'if __name__ == "__main__":'
if insert_marker not in main_content:
    insert_marker = "if __name__ == '__main__':"

if insert_marker in main_content:
    parts = main_content.split(insert_marker, 1)
    merged = parts[0] + "\n" + extension + "\n\n" + insert_marker + parts[1]

    with open("nct_pot_api.py", "w") as f:
        f.write(merged)

    print("Successfully merged bulk export endpoints!")
else:
    print("Warning: Could not find insertion point. Appending to end.")
    with open("nct_pot_api.py", "a") as f:
        f.write("\n\n" + extension)
PYEOF

echo "Done. Backup saved as nct_pot_api.py.bak"
