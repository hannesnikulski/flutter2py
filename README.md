# Laughing Falcon

Converts Flutter API documentation into Python stubs with docstrings & type hints.

- Generates Python stubs for Flutter classes, mixins, and enums
- Pulls docstrings from the official Flutter API site and links back to the source
- Method signatures include type annotations including generics

The generated code is intended as typed stubs or starting points. The methods themselves are not implemented.

## Requirements

- Tested for Python 3.13
- `beautifulsoup4==4.13.4`
- `parsy==2.1`
- `requests==2.32.4`

## Installation

```bash
pip install git+https://github.com/hannesnikulski/laughing-falcon.git
pip install -r requirements.txt
```

## Quick Start

```python
from laughing_falcon import FlutterClass, FlutterMixin, FlutterEnum

urls = [
    # Classes
    "https://api.flutter.dev/flutter/dart-core/List-class.html",
    "https://api.flutter.dev/flutter/widgets/Element-class.html",

    # Enums
    "https://api.flutter.dev/flutter/rendering/MainAxisAlignment.html",
    "https://api.flutter.dev/flutter/dart-ui/FilterQuality.html",

    # Mixins
    "https://api.flutter.dev/flutter/rendering/RenderProxyBoxMixin-mixin.html",
    "https://api.flutter.dev/flutter/widgets/RootElementMixin-mixin.html"
]

# Write all classes to one file
with open("output.py", "w") as f:
    for entry in urls:
        print(f"Working on: {entry}")

        if entry.endswith("class.html"):
            src = FlutterClass.fromURL(entry)

        elif entry.endswith("mixin.html"):
            src = FlutterMixin.fromURL(entry)

        else:
            src = FlutterEnum.fromURL(entry)

        f.write(src.toString() + "\n")
```

The output will look like this:

```python
class List(Generic[E]):
    """
    https://api.flutter.dev/flutter/dart-core/List-class.html
    """

    def __add__(self, other: list[E]) -> list[E]:
        """
        Returns the concatenation of this list and `other`.
        
        Flutter API Reference: https://api.flutter.dev/flutter/dart-core/List/operator_plus.html
        """
        raise NotImplementedError

    ...


class Element(DiagnosticableTree):
    """
    https://api.flutter.dev/flutter/widgets/Element-class.html
    """

    def __init__(self, widget: Widget) -> None:
        """
        Creates an element that uses the given widget as its configuration.
        
        Flutter API Reference: https://api.flutter.dev/flutter/widgets/Element/Element.html
        """
        raise NotImplementedError

    ...


class MainAxisAlignment(Enum):
    """
    https://api.flutter.dev/flutter/rendering/MainAxisAlignment.html
    """

    start = 0
    """
    Place the children as close to the start of the main axis as possible.
    """
    ...
```

### Notes

- How Flutter presents its documentation may change over time. This tool is not guaranteed to work with future
  versions of the Flutter API reference documentation.
- For each class the package may fetch the corresponding webpage from the Flutter repository. Be considerate when
  processing many URLs.

## License

This project is licensed under the MIT License. See the LICENSE file for details.
