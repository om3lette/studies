default: check-format lint check-cognitive-complexity statical-analysis check-dead-code scan-for-vulnerabilities scan-test-vulnerabilities test

src_path := 'src'
tests_path := 'tests'

# Apply formatting
format:
    black {{ src_path }}

# Check the code formatting
check-format:
    black --check --diff {{ src_path }}

# Run linter
lint:
    flake8 {{ src_path }}

# Check cognitive complexity
check-cognitive-complexity:
    flake8 --isolated --select=CCR001 --max-cognitive-complexity=7 {{ src_path }}

# Run statical analysis
statical-analysis:
    pyrefly check {{ src_path }}

# Check for dead code
check-dead-code:
    vulture {{ src_path }} {{ tests_path }} vulture_whitelist.py

# Scan for vulnerabilities
scan-for-vulnerabilities:
    bandit -r {{ src_path }}

# Pytest uses assert for test expectations. Keep B101 enabled for src.
scan-test-vulnerabilities:
    bandit -r {{ tests_path }} --skip B101

# Run tests
[positional-arguments]
test *args:
    timeout 30s pytest -q "$@"
