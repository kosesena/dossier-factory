"""§4 Pages: a served text's header and prose, and the excerpts a citation may use."""

import re

from .support import collapse, sentences

MAX_EXCERPT_CHARS = 500
LITE_CUT_CHARS = 300     # a `lite` snippet of exactly this length may have been cut off
ELLIPSIS = r"\.\.\.|…"
STARTS_WITH_ELLIPSIS = re.compile(rf"\s*(?:{ELLIPSIS})")
ENDS_WITH_ELLIPSIS = re.compile(rf"(?:{ELLIPSIS})[\"”’)]*\s*\Z")
HEADER_LINE = re.compile(r"(?P<name>[^\W\d_]+(?:-[^\W\d_]+)*): ")


def is_header_line(line):
    """`Name: value`, the name a capitalised word or several joined by `-`."""
    match = HEADER_LINE.match(line)
    return bool(match) and all(
        len(word) > 1 and word[0].isupper() and word[1:].islower()
        for word in match["name"].split("-"))


def prose_of(text):
    """The text after the header: all of it when the first line is not a header line."""
    lines = text.splitlines()
    if not lines or not is_header_line(lines[0]):
        return text
    end = next((i for i, line in enumerate(lines) if not line), len(lines))
    return "\n".join(lines[end + 1:])


def as_excerpt(sentence):
    """The sentence as a citation excerpt, or None when it is too long or empty."""
    excerpt = collapse(sentence)
    return excerpt if 0 < len(excerpt) <= MAX_EXCERPT_CHARS else None


def snippet_excerpts(snippet):
    """The excerpts of a search snippet: every sentence of its prose, except one at an edge
    that shows a cut, since the lost words could take back what it seems to state. A sentence
    that a line break follows is whole. Otherwise the last may be cut when the snippet ends in
    an ellipsis or is exactly as long as a cut one, and the first when the snippet begins with
    an ellipsis. Header lines are not prose."""
    found = sentences(snippet)
    cut = set()
    if not _ends_with_line_break(snippet) and (
            len(snippet) == LITE_CUT_CHARS or ENDS_WITH_ELLIPSIS.search(snippet)):
        cut.add(len(found) - 1)
    if STARTS_WITH_ELLIPSIS.match(snippet):
        cut.add(_leading_cut(snippet.lstrip()))
    return [excerpt for index, sentence in enumerate(found)
            if index not in cut and not is_header_line(sentence)
            and (excerpt := as_excerpt(sentence))]


def _ends_with_line_break(text):
    """Whether a line break, as A.1 splits lines, follows the last words of the text."""
    trailing = text[len(text.rstrip()):]
    return len(f"{trailing}.".splitlines()) > 1


def _leading_cut(snippet):
    """For a snippet that begins with an ellipsis, the index of the sentence holding the
    first words after it, or None when a line break follows that sentence."""
    first_line = snippet.splitlines()[0]
    on_first_line = sentences(first_line)
    # `...` before a space splits off as a sentence of its own: the cut is in the next one.
    index = next((i for i, s in enumerate(on_first_line) if any(map(str.isalnum, s))), None)
    ends_its_line = first_line != snippet and index == len(on_first_line) - 1
    return None if ends_its_line else index


def excerpts(text):
    """The candidate excerpts of a served text: the sentences of its prose."""
    return [excerpt for sentence in sentences(prose_of(text)) if (excerpt := as_excerpt(sentence))]
