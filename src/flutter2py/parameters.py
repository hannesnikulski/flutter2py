from typing import Optional

from bs4 import Tag

from .misc import findHTMLTag, findAllHTMLTags
from .types import FlutterType

dartBuiltinMap = {
    "true": "True",
    "false": "False",
    "null": "None",
}


class FlutterParameter:
    """
    A class representing a parameter in a Flutter method.
    """

    def __init__(self, tag: Tag):
        self.tag = tag

    def getDefaultValue(self) -> Optional[str]:
        """
        Extracts and returns the default value of the parameter if it exists.
        If no default value is found, returns the value itself.
        """
        valueTag = findHTMLTag(self.tag, "span", attrs={"class": "default-value"})
        if valueTag is None:
            return None

        value = valueTag.get_text(strip=True)
        return dartBuiltinMap.get(value, value)

    def getName(self) -> str:
        """
        Extracts and returns the name of the parameter.
        """
        nameTag = findHTMLTag(self.tag, "span", attrs={"class": "parameter-name"})

        assert nameTag is not None, f"Unable to find parameter name in: {self.tag}"
        return nameTag.get_text()

    def getType(self) -> FlutterType:
        """
        Extracts and returns the type of the parameter as a string.
        Converts the Flutter type annotation to its Python equivalent.
        """
        typeAnnotation = findHTMLTag(self.tag, "span", attrs={"class": "type-annotation"})
        assert typeAnnotation is not None, "Could not find type annotation for flutter parameter"

        return FlutterType(typeAnnotation.get_text())

    def toString(self) -> str:
        """
        Returns a string representation of the parameter.
        """
        code = f"{self.getName()}: {self.getType().toString()}"
        if (defaultValue := self.getDefaultValue()) is not None:
            return f"{code} = {defaultValue}"

        return code


class FlutterFunctionParameter(FlutterParameter):
    """
    Represents a parameter of a Flutter function with methods for extracting its type and parameters list.
    """

    def getFunctionParameters(self) -> list[str]:
        """
        Extracts and returns a list of parameters with their type annotations from a function parameter.
        """
        parameters = []
        for parameter in findAllHTMLTags(self.tag, "span", attrs={"class": "parameter"}, recursive=False):
            typeAnnotation = findHTMLTag(parameter, "span", attrs={"class": "type-annotation"})
            assert typeAnnotation is not None, "Could not find type annotation for flutter function parameter parameter"

            parameters.append(typeAnnotation.get_text(strip=True))

        return parameters

    def getReturnType(self) -> str:
        """
        Returns the type annotation for the return value of the flutter function parameter.
        """
        typeAnnotation = findHTMLTag(self.tag, "span", attrs={"class": "type-annotation"})
        assert typeAnnotation is not None, "Could not find type annotation for flutter function parameter"

        return typeAnnotation.get_text(strip=True)

    def getType(self) -> FlutterType:
        """
        Extracts and returns the type of the function parameter as a string.
        Converts the Flutter type annotation to its Python equivalent.
        """
        return FlutterType(f"{self.getReturnType()} Function({", ".join(self.getFunctionParameters())})")
