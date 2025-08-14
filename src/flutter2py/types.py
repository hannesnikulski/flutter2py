import re

import parsy

dartBuiltins = {
    "double": "float",
    "String": "str",
    "List": "list",
    "Set": "set",
    "Map": "dict",
    "dynamic": "Any",
    "Object": "Any",
    "void": "None"
}

# Basic parser helpers.
optWhitespace = parsy.whitespace.optional()
comma = optWhitespace >> parsy.regex(",") << optWhitespace

# Forward declaration for recursive type grammars.
nonOptionalType = parsy.forward_declaration()

identifier = parsy.regex(r"[A-Za-z_]\w*")
mappedIdentifier = identifier.map(lambda t: dartBuiltins.get(t, t))

# Optional type modifier (e.g., "int?" -> "Optional[int]").
optionalType = (nonOptionalType << parsy.string("?")).map(lambda t: f"Optional[{t}]")


@parsy.generate
def recordType():  # type: ignore[no-untyped-def]
    """
    Parses Dart record types, e.g., "(int, String)" -> "tuple[int, str]".
    """
    items = yield parsy.string("(") >> dartTypeParser.sep_by(comma) << parsy.string(")")
    return f"tuple[{", ".join(items)}]"


@parsy.generate
def genericType():  # type: ignore[no-untyped-def]
    """
    Parses generic types, e.g., "List<int>" -> "List[int]".
    """
    name = yield mappedIdentifier
    parameters = yield parsy.string("<") >> dartTypeParser.sep_by(comma) << parsy.string(">")
    return f"{name}[{", ".join(parameters)}]"


@parsy.generate
def functionSignature():  # type: ignore[no-untyped-def]
    """
    Parses a single trailing function signature part: "Function(T1, T2)[?]".
    Returns a tuple of "T1, T2" and a boolean indicating optionality.
    Note: Ignores positional and named parameters as of now.
    """
    parameterTypes = yield parsy.string("Function(") >> dartTypeParser.sep_by(comma) << parsy.string(")")
    optional = yield parsy.string("?").optional()

    return ", ".join(parameterTypes), optional is not None


@parsy.generate
def functionType():  # type: ignore[no-untyped-def]
    """
    Parses (chained) function types, transforming Dart function-typed parameters
    into Python "Callable[..., ...]" chains, respecting optional markers.
    """
    currentType = yield nonFunctionType
    signatures = yield (parsy.whitespace >> functionSignature).at_least(1)

    for signature, isOptional in signatures:
        currentType = f"Callable[[{signature}], {currentType}]"
        if isOptional:
            currentType = f"Optional[{currentType}]"

    return currentType


# Compose the full type parser.
nonFunctionType = recordType | genericType | mappedIdentifier
nonOptionalType.become(functionType | nonFunctionType)
dartTypeParser = optionalType | nonOptionalType


class FlutterType:
    """
    Represents a Dart type annotation and its converted Python type hint.
    """

    def __init__(self, rawType: str):
        # Remove Dart function type arrows (Unicode "→", "↔")
        sanitizedType = re.sub(r"\s*(→)\s*", " ", rawType)
        sanitizedType = re.sub(r"\s*(↔)\s*", " ", sanitizedType)

        # Collapse all whitespace (spaces, tabs, newlines) into a single space
        normalizedType = re.sub(r"\s+", " ", sanitizedType)

        # Remove surrounding whitespace.
        self.dartType = normalizedType.strip()

        # Convert the Dart type to a Python type hint.
        self.pythonType: str = dartTypeParser.parse(self.dartType)

    def toString(self) -> str:
        """
        Returns the Python type hint representation of the parsed Dart type.
        """
        return self.pythonType
