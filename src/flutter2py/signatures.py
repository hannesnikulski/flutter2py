from typing import Optional

from bs4 import Tag

from .misc import findHTMLTag, findAllHTMLTags
from .parameters import FlutterParameter, FlutterFunctionParameter
from .types import FlutterType


class FlutterSignature:
    """
    Baseclass representing the signature of a Flutter method.
    """

    def __init__(self, tag: Tag) -> None:
        self.tag = tag

        self.parameters: list[FlutterParameter] = []
        self.returnType: Optional[FlutterType] = None

        self._initParameters()

    def _initParameters(self) -> None:
        """
        Parses the HTML tag to extract all parameters and return type, if present.
        """
        for parameterTag in findAllHTMLTags(self.tag, "span", attrs={"class": "parameter"}, recursive=False):
            if "returntype" in parameterTag["class"]:
                self.returnType = FlutterType(parameterTag.get_text())

            elif parameterTag.find("span", attrs={"class": "parameter"}):
                self.parameters.append(FlutterFunctionParameter(parameterTag))

            else:
                self.parameters.append(FlutterParameter(parameterTag))

    def getParameters(self) -> list[str]:
        """
        Returns a list of the function's parameters.
        """
        return [parameter.toString() for parameter in self.parameters]

    def getReturnType(self) -> str:
        """
        Returns the string representation of the return type, if available.
        """
        if self.returnType:
            return self.returnType.toString()

        return "None"

    def toString(self) -> str:
        """
        Returns the string representation of the function signature.
        """
        signature = ", ".join(self.getParameters())
        return f"({signature}) -> {self.getReturnType()}:"


class FlutterConstantSignature(FlutterSignature):
    """
    A subclass of FlutterSignature representing the signature of a Flutter constant.
    Note: A Flutter constant is turned into a Python classmethod.
    """

    def getParameters(self) -> list[str]:
        """
        Returns a list of parameter strings for the constant signature.
        """
        return ["cls"]

    def getReturnType(self) -> str:
        """
        Returns the return type string for the constant signature.
        """
        if href := findHTMLTag(self.tag, "a"):
            return href.get_text(strip=True)

        return "None"


class FlutterConstructorSignature(FlutterSignature):
    """
    A subclass of FlutterSignature representing the signature of a Flutter constructor.
    """

    def __init__(self, tag: Tag, isInitMethod: bool, className: str):
        super().__init__(tag)

        self.isInitMethod = isInitMethod
        self.className = className

    def getParameters(self) -> list[str]:
        """
        Returns the list of parameter strings for the constructor signature.
        """
        if self.isInitMethod:
            return ["self"] + super().getParameters()

        return ["cls"] + super().getParameters()

    def getReturnType(self) -> str:
        """
        Returns the return type string for the constructor signature.
        """
        if not self.isInitMethod:
            return self.className

        return "None"


class FlutterInstanceMethodSignature(FlutterSignature):
    """
    A subclass of FlutterSignature representing the signature of a Flutter instance method.
    """

    def getParameters(self) -> list[str]:
        """
        Returns the list of parameter strings for the method signature.
        """
        return ["self"] + super().getParameters()


class FlutterPropertySignature(FlutterSignature):
    """
    A subclass of FlutterSignature representing the signature of a Flutter property.
    """

    def __init__(self, tag: Tag, isSetter: bool = False) -> None:
        super().__init__(tag)

        self.isSetter = isSetter

    def _initParameters(self) -> None:
        """
        Initializes the return type by extracting the text from the property tag.
        """
        self.returnType = FlutterType(self.tag.get_text())

    def getParameters(self) -> list[str]:
        """
        Returns the list of parameter strings for the property signature.
        """
        parameters = ["self"]
        if self.isSetter:
            assert self.returnType is not None, "No return type set for setter method!"
            parameters += [f"value: {self.returnType.toString()}"]

        return parameters


class FlutterStaticSignature(FlutterSignature):
    """
    A subclass of FlutterSignature representing the signature of a static method or property.
    Note: This class only exists for semantic purposes.
    """

    pass
