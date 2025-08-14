from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import Optional, Callable

import requests
from bs4 import BeautifulSoup, Tag

from .methods import (
    FlutterMethod,
    FlutterConstant,
    FlutterConstructor,
    FlutterInstanceMethod,
    FlutterOperator,
    FlutterProperty,
    FlutterStaticMethod, FlutterSetterProperty
)
from .misc import findHTMLTag, indentString, findAllHTMLTags

MethodCallback = Callable[[Tag, Tag], None]


class FlutterStructure(ABC):
    """
    A base class representing a structure parsed from an HTML document using BeautifulSoup.
    """

    def __init__(self, soup: BeautifulSoup):
        self.soup = soup
        self.link: Optional[str] = None

    @classmethod
    def fromSoup(cls, soup: BeautifulSoup) -> FlutterStructure:
        """
        Creates an instance from a BeautifulSoup object.
        """
        flutterStructure = cls(soup)
        flutterStructure._initialize()

        return flutterStructure

    @classmethod
    def fromString(cls, string: str) -> FlutterStructure:
        """
        Creates an instance from an HTML string.
        """
        soup = BeautifulSoup(string, "html.parser")
        return cls.fromSoup(soup)

    @classmethod
    def fromURL(cls, url: str) -> FlutterStructure:
        """
        Creates an instance from a URL by fetching the content.
        """
        response = requests.get(url)
        flutterStructure = cls.fromString(response.text)
        flutterStructure.link = url

        return flutterStructure

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Returns the name of the structure.
        """
        raise NotImplementedError("Subclasses must implement this method!")

    def _initialize(self) -> None:
        """
        Initializes the internal structure of the object. This method is intended to perform
        any necessary setup or preparation related to the internal structure of the instance.
        """
        self._initializeStructure()

    def _initializeGenericMethod(
            self,
            sectionId: str,
            methodType: str,
            callback: MethodCallback,
            ignore_inherited: bool = True
    ) -> None:
        """
        Initializes a generic method by processing a specific section of an HTML document.
        """
        wrapper = findHTMLTag(self.soup, "section", {"id": sectionId})

        if wrapper is None:
            return

        tags = findAllHTMLTags(wrapper, "dt", attrs={"class": methodType})
        for tag in tags:
            if ignore_inherited and "inherited" in tag["class"]:
                continue

            descriptionTag = tag.find_next_sibling("dd")
            if isinstance(descriptionTag, Tag):
                callback(tag, descriptionTag)

            else:
                raise ValueError("Unable to find description tag for method!")

    def _initializeStructure(self) -> None:
        """
        Override this method in a subclass to initialize the structure.
        """
        raise NotImplementedError("Subclasses must implement this method!")

    def getDocstring(self) -> str:
        """
        Generates a docstring.
        """
        if self.link is None:
            return ""

        return f'"""\n{self.link}\n"""\n'

    @abstractmethod
    def getNameTag(self) -> Tag:
        """
        Abstract method to get the tag containing the name.
        """
        raise NotImplementedError("Subclasses must implement this method!")

    @abstractmethod
    def toString(self) -> str:
        """
        Abstract method to return the string representation.
        """
        raise NotImplementedError("Subclasses must implement this method!")


class FlutterClass(FlutterStructure):
    """
    Represents a Flutter class structure parsed from an HTML document.
    """

    def __init__(self, soup: BeautifulSoup):
        super().__init__(soup)

        self.dunderMethods: list[FlutterMethod] = []
        self.methods: list[FlutterMethod] = []

        self.className: Optional[str] = None
        self.baseClasses: list[str] = []

    @property
    def name(self) -> str:
        """
        Returns the name of the class.
        Calls `_initializeStructure` is the `className` property is not set.
        """
        if self.className is None:
            self._initializeStructure()
            return self.name

        return self.className

    def _initialize(self, ignore_inherited: bool = True, ignore_from_extension: bool = True) -> None:
        """
        Initializes the FlutterClass by processing different sections and categorizing methods.
        """
        super()._initialize()

        def constructorCallback(tag: Tag, descriptionTag: Tag) -> None:
            constructor = FlutterConstructor(tag, descriptionTag, self.name)
            if constructor.isInitConstructor:
                self.dunderMethods.append(constructor)

            else:
                self.methods.append(constructor)

        def propertyCallback(tag: Tag, descriptionTag: Tag) -> None:
            methods: dict[str, Optional[FlutterProperty]] = {"getter": FlutterProperty(tag, descriptionTag), "setter": None}

            featuresTag = findHTMLTag(descriptionTag, "div", attrs={"class": "features"})
            if featuresTag is not None:
                features = [
                    tag.get_text(strip=True)
                    for tag in findAllHTMLTags(featuresTag, "div", attrs={"class": "feature"}, recursive=False)
                ]

                if "inherited-getter" in features and ignore_inherited:
                    methods["getter"] = None

                elif "no-setter" not in features:
                    methods["setter"] = FlutterSetterProperty(tag, descriptionTag)

            for key in ("getter", "setter"):
                method = methods[key]
                if method is not None:
                    self.methods.append(method)

        categories: list[tuple[str, str, MethodCallback]] = [
            ("constructors", "callable", constructorCallback),
            ("operators", "callable", lambda tag, nextTag: self.dunderMethods.append(FlutterOperator(tag, nextTag))),
            ("constants", "constant", lambda tag, nextTag: self.methods.append(FlutterConstant(tag, nextTag, self.name))),
            ("static-methods", "callable", lambda tag, nextTag: self.methods.append(FlutterStaticMethod(tag, nextTag))),
            ("instance-properties", "property", propertyCallback),
            ("instance-methods", "callable", lambda tag, nextTag: self.methods.append(FlutterInstanceMethod(tag, nextTag))),
        ]

        for sectionId, methodType, callback in categories:
            def callbackWrapper(tag: Tag, descriptionTag: Tag) -> None:
                fromExtension = descriptionTag.find("p", {"class": "from-extension"})
                if fromExtension is None or not ignore_from_extension:
                    callback(tag, descriptionTag)

            self._initializeGenericMethod(sectionId, methodType, callbackWrapper, ignore_inherited)

    def _initializeClassName(self, tag: Tag) -> None:
        """
        Initializes the class name by parsing and extracting relevant details from the given tag.
        """
        typeParameterTag = tag.find("span", attrs={"class": "type-parameter"})
        if typeParameterTag is not None:
            genericType, _, _ = typeParameterTag.get_text(strip=True).partition(" extends ")
            self.baseClasses.append(f"Generic[{genericType}]")

        classTag = tag.find(string=True, recursive=False)
        assert classTag is not None, "Could not find class name tag!"

        rawClassName = classTag.get_text(strip=True)
        self.className = re.sub(r"[^A-Za-z0-9_]+$", "", rawClassName)

    def _initializeInheritance(self, tag: Tag) -> None:
        """
        Initializes the inheritance details.
        """
        inheritanceTag = findHTMLTag(tag, "dt", string="Inheritance")
        if inheritanceTag is None:
            return

        descriptionTag = inheritanceTag.find_next_sibling("dd")
        assert isinstance(descriptionTag, Tag), "Could not find inheritance description tag"

        baseclassTags = descriptionTag.find_all("li")
        assert len(baseclassTags) >= 2, "Need at least one base class (this class included)"

        baseclass = baseclassTags[-2].get_text(strip=True)
        self.baseClasses.append(baseclass)

    def _initializeStructure(self) -> None:
        """
        Initializes the structure of the class.
        """
        tag = findHTMLTag(self.soup, "dl", attrs={"class": "dl-horizontal"})

        self._initializeClassName(self.getNameTag())
        if tag is not None:
            self._initializeInheritance(tag)

    def getNameTag(self) -> Tag:
        """
        Retrieves the name tag for the Flutter class.
        """
        nameTag = findHTMLTag(self.soup, "span", {"class": "kind-class"})

        assert nameTag is not None, "Could not find name for class"
        return nameTag

    def toString(self) -> str:
        """
        Converts the Flutter class to a Python class representation as a string.
        """
        # Sort dunder methods alphabetically expect for the __init__ method, which comes first.
        dunderMethods = self.dunderMethods[:1] + sorted(self.dunderMethods[1:], key=lambda method: method.name)

        methods = "\n".join(method.toString() for method in dunderMethods + self.methods)
        classBody = f"{self.getDocstring()}\n{methods}"

        return f"""class {self.name}({", ".join(self.baseClasses)}):\n{indentString(classBody)}"""


class FlutterMixin(FlutterClass):
    """
    Represents a Flutter mixin structure, which is similar to a Flutter class, but with a different designation.
    """

    def getNameTag(self) -> Tag:
        """
        Retrieves the name tag for the Flutter mixin.
        """
        nameTag = findHTMLTag(self.soup, "span", {"class": "kind-mixin"})
        assert nameTag is not None, "Could not find name for mixin"

        return nameTag


class FlutterEnumValue:
    """
    Represents a value in a Flutter enum, typically parsed from an HTML document.
    """

    def __init__(self, valueTag: Tag, descriptionTag: Tag):
        self.valueTag = valueTag
        self.descriptionTag = descriptionTag

    @property
    def name(self) -> str:
        """
        Retrieves the name of the enum value.
        """
        nameTag = findHTMLTag(self.valueTag, "span", attrs={"class": "name"})

        assert nameTag is not None, "Could not find name for flutter enum value"
        return nameTag.get_text()

    def getDescription(self) -> Optional[str]:
        """
        Retrieves the description of the enum value.
        """
        paragraph = findHTMLTag(self.descriptionTag, "p")
        if paragraph is None:
            return None

        return paragraph.get_text(strip=True)

    def toString(self, index: int) -> str:
        """
        Converts the enum value to a Python representation.
        """
        if (description := self.getDescription()) is not None:
            return f'{self.name} = {index}\n"""\n{description}\n"""\n'

        return f"{self.name} = {index}"


class FlutterEnum(FlutterStructure):
    """
    Represents a Flutter enum, typically parsed from an HTML document.
    """

    def __init__(self, soup: BeautifulSoup):
        super().__init__(soup)

        self.values: list[FlutterEnumValue] = []

    @property
    def name(self) -> str:
        """
        Returns the name of the enum.
        """
        return self.getNameTag().get_text(strip=True)

    def _initialize(self, ignore_inherited: bool = True) -> None:
        """
        Initializes the enum by extracting the enum values from the HTML.
        """
        wrapper = findHTMLTag(self.soup, "section", {"id": "values"})
        if wrapper is None:
            return

        values = findHTMLTag(wrapper, "dl", {"class": "properties"})
        if values is None:
            return

        dtTags = findAllHTMLTags(values, "dt")
        ddTags = findAllHTMLTags(values, "dd")

        for dtTag, ddTag in zip(dtTags, ddTags):
            if ignore_inherited and "inherited" in dtTag["class"]:
                continue

            self.values.append(FlutterEnumValue(valueTag=dtTag, descriptionTag=ddTag))

    def getNameTag(self) -> Tag:
        """
        Retrieves the tag representing the name of the enum.
        """
        nameTag = findHTMLTag(self.soup, "span", {"class": "kind-enum"})
        assert nameTag is not None, "Could not find name for enum"

        return nameTag

    def toString(self) -> str:
        """
        Generates a Python representation of the Flutter enum.
        """
        values = "\n".join(value.toString(index) for index, value in enumerate(self.values))
        body = indentString(f"{self.getDocstring()}\n{values}")

        return f"class {self.name}(Enum):\n{body}"
