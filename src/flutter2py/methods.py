import string
from abc import ABC, abstractmethod

from bs4 import Tag
from bs4.element import NavigableString

from .misc import findHTMLTag, indentString, getHTMLAttribute
from .signatures import (
    FlutterSignature,
    FlutterConstantSignature,
    FlutterConstructorSignature,
    FlutterInstanceMethodSignature,
    FlutterPropertySignature,
    FlutterStaticSignature
)

FLUTTER_API_BASE_URL = "https://api.flutter.dev/flutter/"


class FlutterMethod(ABC):
    """
    Abstract base class for Flutter methods, representing common functionality
    for methods in Flutter.
    """

    def __init__(self, tag: Tag, descriptionTag: Tag):
        self.tag = tag
        self.descriptionTag = descriptionTag

    @property
    def hyperlink(self) -> str:
        """
        Returns the full URL link for the method.
        """
        nameTag = self.getNameTag()
        linkTag = findHTMLTag(nameTag, "a")

        assert linkTag is not None, "Could not find link for flutter method"
        href = getHTMLAttribute(linkTag, "href")

        assert href is not None, "Link for flutter method does not have a href"
        return href

    @property
    def name(self) -> str:
        """
        Returns the name of the method.
        """

        return self.getNameTag().get_text()

    @property
    @abstractmethod
    def signature(self) -> FlutterSignature:
        """
        Abstract method for retrieving the method signature.
        """
        raise NotImplementedError("Subclasses must implement this method!")

    def getDocstring(self) -> str:
        """
        Returns the docstring for the method.
        """
        segments: list[str] = []

        for child in self.descriptionTag.children:
            if isinstance(child, NavigableString):
                text = child.strip()
                if text in string.punctuation and segments:
                    segments[-1] += text

                elif text:
                    segments.append(text)

            elif isinstance(child, Tag) and child.name != "div":
                segments.append(f"`{child.get_text(strip=True)}`")

        docstring = f"Flutter API Reference: {FLUTTER_API_BASE_URL + self.hyperlink}"
        if segments:
            docstring = f"{" ".join(segments)}\n\n" + docstring

        return f'"""\n{docstring}\n"""'

    def getNameTag(self) -> Tag:
        """
        Returns the HTML tag that contains the name of the method.
        """
        nameTag = findHTMLTag(self.tag, "span", attrs={"class": "name"})

        assert nameTag is not None, "Could not find method name"
        return nameTag

    def getSignatureTag(self) -> Tag:
        """
        Returns the HTML tag that contains the signature of the method.
        """
        signatureTag = findHTMLTag(self.tag, "span", attrs={"class": "signature"})

        assert signatureTag is not None, "Could not find signature tag"
        return signatureTag

    def toString(self) -> str:
        """
        Converts the method to a string representation in Python code.
        """
        body = indentString(f"{self.getDocstring()}\nraise NotImplementedError")
        return f"def {self.name}{self.signature.toString()}\n{body}\n"


class FlutterConstant(FlutterMethod):
    """
    Represents a constant method in a Flutter class.
    """

    def __init__(self, tag: Tag, nextTag: Tag, className: str):
        super().__init__(tag, nextTag)

        self.className = className

    @property
    def signature(self) -> FlutterSignature:
        """
        Represents a constant method in a Flutter class.
        """
        return FlutterConstantSignature(self.getSignatureTag())

    def toString(self) -> str:
        """
        Returns the string representation of the constant method.
        """
        return f"@classmethod\n{super().toString()}"


class FlutterConstructor(FlutterMethod):
    """
    Represents a constructor method in a Flutter class.
    """

    def __init__(self, tag: Tag, nextTag: Tag, className: str):
        super().__init__(tag, nextTag)

        self.className = className

    @property
    def isInitConstructor(self) -> bool:
        """
        Determines if the constructor is an initialization constructor.
        """
        return "." not in super().name

    @property
    def name(self) -> str:
        """
        Returns the name of the constructor.
        """
        if self.isInitConstructor:
            return "__init__"

        _, name = super().name.split(".")
        return name

    @property
    def signature(self) -> FlutterSignature:
        """
        Returns the signature of the constructor as a FlutterConstructorSignature.
        """
        return FlutterConstructorSignature(self.getSignatureTag(), self.isInitConstructor, self.className)

    def toString(self) -> str:
        """
        Returns the string representation of the constructor.
        """
        if self.isInitConstructor:
            return super().toString()

        return f"@classmethod\n{super().toString()}"


class FlutterInstanceMethod(FlutterMethod):
    """
    Represents an instance method within a Flutter class.
    """

    @property
    def signature(self) -> FlutterSignature:
        """
        Returns the signature of the method as a `FlutterInstanceMethodSignature`.
        """
        return FlutterInstanceMethodSignature(self.getSignatureTag())


class FlutterOperator(FlutterInstanceMethod):
    """
    Represents an operator method within a Flutter class.
    """

    # Dart operators to Python dunder methods.
    dartOperatorMap = {
        # Equality operators.
        "==": "__eq__",

        # Comparison operators.
        "<": "__lt__",
        ">": "__gt__",
        "<=": "__le__",
        ">=": "__ge__",

        # Unary prefix operators-
        "unary-": "__neg__",
        "~": "__invert__",

        # Arithmetic operators.
        "+": "__add__",
        "-": "__sub__",
        "*": "__mul__",
        "/": "__truediv__",
        "~/": "__floordiv__",
        "%": "__mod__",

        # Indexing operators.
        "[]": "__getitem__",
        "[]=": "__setitem__",

        # Bitwise operators.
        "&": "__and__",
        "|": "__or__",
        "^": "__xor__",
        ">>": "__rshift__",
        "<<": "__lshift__",

        # Notes: Darts '>>>' does not have an equivalent in Python dunder method.
    }

    @property
    def name(self) -> str:
        """
        Returns the name of the operator method in Python.
        """
        _, opname = self.getNameTag().get_text().split()

        if opname not in self.dartOperatorMap:
            raise ValueError(f"Unrecognised operator: {opname}")

        return self.dartOperatorMap[opname]

    @property
    def signature(self) -> FlutterSignature:
        """
        Returns the signature of the operator method as a `FlutterInstanceMethodSignature`.
        """
        return FlutterInstanceMethodSignature(self.getSignatureTag())


class FlutterProperty(FlutterMethod):
    """
    Represents a property method within a Flutter class.
    """

    @property
    def signature(self) -> FlutterSignature:
        """
        Returns the signature of the property as a `FlutterPropertySignature`.
        """
        return FlutterPropertySignature(self.getSignatureTag(), isSetter=False)

    def toString(self) -> str:
        """
        Returns the string representation of the property method.
        """
        return f"@property\n{super().toString()}"


class FlutterSetterProperty(FlutterProperty):
    """
    Represents a specific type of property in Flutter that has setter behavior.
    """

    @property
    def signature(self) -> FlutterSignature:
        """
        Returns the signature of the property as a `FlutterPropertySignature`.
        """
        return FlutterPropertySignature(self.getSignatureTag(), isSetter=True)

    def toString(self) -> str:
        """
        Converts the method to a string representation in Python code.
        """
        body = indentString(f"{self.getDocstring()}\nraise NotImplementedError")
        return f"@{self.name}.setter\ndef {self.name}{self.signature.toString()}\n{body}\n"


class FlutterStaticMethod(FlutterMethod):
    """
    Represents a static method within a Flutter class.
    """

    @property
    def signature(self) -> FlutterSignature:
        """
        Returns the signature of the static method as a `FlutterStaticSignature`.
        """
        return FlutterStaticSignature(self.getSignatureTag())

    def toString(self) -> str:
        """
        Returns the string representation of the static method.
        """
        return f"@staticmethod\n{super().toString()}"
