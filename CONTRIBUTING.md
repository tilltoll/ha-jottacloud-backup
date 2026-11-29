# Contributing to Jottacloud Backup for Home Assistant

Thank you for your interest in improving **Jottacloud Backup**!

## Adding a New Language / Translation

Adding another language takes only one JSON file:

1. Copy [`custom_components/jottacloud/strings.json`](custom_components/jottacloud/strings.json) to:
   ```text
   custom_components/jottacloud/translations/<language_code>.json
   ```
   (for example `fr.json`, `nl.json`, `nb.json`, `sv.json`, `es.json`).
2. Translate all string values while keeping every JSON key and `{placeholder}` intact.
3. Verify that all JSON keys match `strings.json` and open a Pull Request!

## Running Tests Locally

No external packages are required to run the built-in unit test suite:

```bash
python3 -m unittest discover -s tests -v
```

## Code Style & Validation

- Keep all Home Assistant integration code asynchronous (`async`/`await`) with zero blocking I/O on the event loop.
- Keep `custom_components/jottacloud/manifest.json` keys sorted alphabetically after `domain` and `name` so Hassfest passes.
- Ensure GitHub Actions (`Unit Tests`, `HACS`, `Hassfest`) pass on your Pull Request.
