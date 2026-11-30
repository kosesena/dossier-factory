"""§4 Pages: a served text's header and prose, and the excerpts a citation may use."""

import re

from .support import collapse, sentences

MAX_EXCERPT_CHARS = 500
SNIPPET_CHARS = 300      # a `lite` snippet this long may have been cut off
ELLIPSIS = re.compile(r"\.\.\.|…")
ENDS_SENTENCE = re.compile(r"[.!?][\"”’)]*\s*\Z")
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
    """The excerpts of a search snippet: only sentences that are certainly whole, because
    the part cut off one could take back what it seems to state. The last counts only when
    a short snippet ends it, and one touching an ellipsis never does."""
    found = sentences(snippet)
    if len(snippet) >= SNIPPET_CHARS or not ENDS_SENTENCE.search(snippet):
        found = found[:-1]
    return [excerpt for sentence in found
            if not ELLIPSIS.search(sentence) and not is_header_line(sentence)
            and (excerpt := as_excerpt(sentence))]


def excerpts(text):
    """The candidate excerpts of a served text: the sentences of its prose."""
    return [excerpt for sentence in sentences(prose_of(text)) if (excerpt := as_excerpt(sentence))]
