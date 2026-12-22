# tidydev

A lightweight CLI to find and clean stale build artifacts and dependency caches (`node_modules`, `.venv`, `__pycache__`, `target`, `.pytest_cache`, `dist`, etc.) across local project folders.

Built with the Python standard library — no external runtime dependencies.

## Why

After a few months of jumping between side projects, `node_modules`, Rust `target/` folders, and old virtualenvs quietly eat tens of gigabytes. `tidydev` scans a workspace directory, checks project marker files so it doesn't touch unrelated folders, sorts matches by size, and lets you inspect or clean them safely.

## Installation

Requires Python 3.10+.

```bash
git clone https://github.com/Yogesh5246/tidydev.git
cd tidydev
pip install -e .
```

Or run directly without installing:

```bash
PYTHONPATH=src python -m tidydev ~/projects
```

## Usage

Scan the current directory:

```bash
tidydev
```

Scan a specific workspace and filter by ecosystem, age, or size:

```bash
tidydev ~/code --ecosystem node --ecosystem python
tidydev ~/code --older-than 30 --min-size 50MB
tidydev ~/code --max-depth 3 --json
```

Preview what would be deleted before removing anything:

```bash
tidydev ~/code --older-than 14 --clean --dry-run
```

Delete matched directories (asks for confirmation unless `--yes` is passed):

```bash
tidydev ~/code --older-than 14 --clean
tidydev ~/code --older-than 14 --clean --yes
```

## Example output

```text
    SIZE  TYPE    AGE  PATH
--------  ------  ---  ------------------------------------------
412.6 MB  node    47d  C:\Users\dev\projects\old-dashboard\node_modules
189.2 MB  python  62d  C:\Users\dev\projects\scraper\.venv
 44.1 MB  rust    19d  C:\Users\dev\projects\cli-exp\target

Found 3 item(s), total 645.9 MB.
```

## Supported targets

- **Node:** `node_modules`, `.next`, `.nuxt`
- **Python:** `.venv`, `venv`, `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`
- **Rust:** `target` (when `Cargo.toml` is present)
- **Java / General:** `.gradle`, `build`, `dist`

## Development

```bash
python -m unittest discover -s tests -v
```

## License

MIT
