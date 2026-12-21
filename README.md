# Local Code Change Impact Analyzer

Compare two Python source trees and find modules and tests that may be affected by a change. The tool parses source into syntax trees, builds a graph of local imports, and traces a dependency path from each affected test to a changed module.

## Run the synthetic demo

```sh
docker build -t local-code-change-impact .
docker run --rm --network none local-code-change-impact
```

A change in the rounding helper reaches both the invoice and dashboard tests through their imports. The unrelated labels test stays outside the candidate set.

Use `python impact.py BEFORE AFTER` with two local source directories. Point each argument at the root where the Python package imports begin. The analysis reads Python files without executing them, ignores formatting-only edits, and lists dynamic import sites for review. Each impact report is conservative at module granularity.

## Next development milestone

Track imported symbols and add optional local test-coverage input to narrow the candidate tests while retaining dependency paths.

## License

This project is available under the [MIT License](LICENSE).
