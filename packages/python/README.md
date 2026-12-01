# Typcast for Python

Typcast generates [Typst](https://typst.app) documents from Python. The
package holds the immutable document model of the Typcast document IR, the
fluent builder, the JSON reader and writer, the semantic validation engine, the
validation against the JSON Schema contract, the Typst emitter, the asset
layer, and the adapter of the Typst CLI.

## Installation

```shell
pip install typcast
```

The package needs Python 3.11 or newer and has no runtime dependency. The
adapter of the compiler needs the Typst CLI on the host; the SDK neither
bundles nor installs it.

## Usage

```python
from typcast import DocumentBuilder, bold, text

document = (
    DocumentBuilder()
    .title("Report")
    .heading(1, "Revenue")
    .paragraph(text("The revenue grew by "), bold(text("12 percent")))
    .build()
)

print(document.to_typst())
```

The builder is mutable, holds one document, and is not thread-safe. The method
`build()` returns an immutable snapshot that a later call of the builder does
not change.

The method `to_typst()` returns the Typst source of the document as a string.
The function `compile_pdf(document)` turns the document into a PDF with the
Typst CLI, and the function `write_pdf(document, path)` writes it to a file.

## Documentation

The repository holds the specification of the SDK, the node catalog, the
diagnostics catalog, and the requirements index:

- <https://github.com/zuudevs/typcast>

## License

Apache-2.0. The file `LICENSE` holds the license.
