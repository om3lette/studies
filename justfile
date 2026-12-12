default: format-check lint cognitive-complexity statical-analysis check-dead-code scan-for-vulnerabilities

src_path := 'src'

# Apply formatting
format:
    black {{ src_path }}

# Check the code formatting
format-check:
    black --check --diff {{ src_path }}

# Run linter
lint:
    flake8 src --extend-ignore=CCR001

# Check cognitive complexity
cognitive-complexity:
    flake8 --max-cognitive-complexity=7 --select=CCR001

# Run statical analysis
statical-analysis:
    pyrefly check {{ src_path }}

# Check for dead code
check-dead-code:
    vulture {{ src_path }}

# Scan for vulnerabilities
scan-for-vulnerabilities:
    bandit -r {{ src_path }}
