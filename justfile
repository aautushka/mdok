# Format all source code with ruff
fmt:
    ruff format .

# Run all tests
test:
    pytest

# Randomly display an example document from examples/
example:
    #!/usr/bin/env bash
    set -euo pipefail
    file=$(find examples -type f \( -name "*.md" -o -name "*.docx" \) | sort -R | head -n 1)
    echo "Opening: $file"
    python3 -m mdok "$file"


