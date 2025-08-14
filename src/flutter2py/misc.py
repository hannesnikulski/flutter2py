from typing import Optional, Any

from bs4 import Tag


def indentString(string: str, indent: str = " " * 4) -> str:
    """
    Adds indentation to each line of the input string.
    """
    return "".join(map(lambda line: indent + line, string.splitlines(keepends=True)))


def findAllHTMLTags(tag: Tag, *args: Any, **kwargs: Any) -> list[Tag]:
    """
    Find all tags in an HTML document that match a given name and criteria.
    """
    return [result for result in tag.find_all(*args, **kwargs) if isinstance(result, Tag)]


def findHTMLTag(tag: Tag, *args: Any, **kwargs: Any) -> Optional[Tag]:
    """
    Searches for a specific HTML tag within the given `Tag` object.

    This function uses Beautiful Soup's `find` method to locate the first
    matching tag. If the result is `None` or an instance of `Tag`, it returns
    the result. Otherwise, it raises a `TypeError`.
    """
    htmlTag = tag.find(*args, **kwargs)
    if htmlTag is None or isinstance(htmlTag, Tag):
        return htmlTag

    raise TypeError(f"Expected Tag but got {type(htmlTag).__name__}")


def getHTMLAttribute(tag: Tag, attribute: str) -> Optional[str]:
    """
    Retrieves the value of a specified attribute from the given HTML tag.

    If the attribute value is a list (e.g., for the `class` attribute in HTML),
    this function returns the first item in the list. If the attribute does not
    exist, it returns `None`.
    """
    value = tag.get(attribute, None)
    if isinstance(value, list):
        return value[0]

    return value
