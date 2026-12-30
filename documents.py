"""Translate text, Markdown and subtitle files while keeping their layout.

`translate` is any function that takes one sentence and returns its translation.
"""
import re

MAX_SENTENCE = 400
SENTENCE_END = re.compile(r"(?<=[.!?…؟۔])\s+|(?<=[.!?][\"”’)])\s+|(?<=[。！？])")
ABBREVIATION = re.compile(r"(?:^|\s)(?:Mr|Mrs|Ms|Dr|Prof|St|No|Fig|vs|e\.g|i\.e|[A-Z])\.$")
MARKER = re.compile(r"^\s*(?:(?:#{1,6}|>)\s*|(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?)*")
TIMING = re.compile(r"^\s*(?:\d+:)?\d{1,2}:\d{2}[.,]\d+\s*-->")
NO_SPACE_LANGUAGES = {"ja", "zh", "zt", "th"}


def sentences(text):
    """Split into sentences, and split very long ones so the model does not cut them off."""
    merged = []
    for piece in SENTENCE_END.split(text.strip()):
        if merged and ABBREVIATION.search(merged[-1]):
            merged[-1] += " " + piece
        elif piece:
            merged.append(piece)
    result = []
    for piece in merged:
        while len(piece) > MAX_SENTENCE:
            cut = max(piece.rfind(mark, 0, MAX_SENTENCE) for mark in (", ", "; ", "، "))
            cut = cut + 1 if cut > 0 else piece.rfind(" ", 0, MAX_SENTENCE)
            cut = cut if cut > 0 else MAX_SENTENCE
            result.append(piece[:cut].strip())
            piece = piece[cut:].strip()
        result.append(piece)
    return result


class Translator:
    def __init__(self, translate, target=""):
        self._translate = translate
        self._joiner = "" if target in NO_SPACE_LANGUAGES else " "
        self._seen = {}

    def text(self, value):
        """Translate a piece of text. Numbers, symbols and empty text stay as they are."""
        if not any(char.isalpha() for char in value):
            return value
        parts = []
        for sentence in sentences(value):
            if sentence not in self._seen:
                self._seen[sentence] = self._translate(sentence) if any(map(str.isalpha, sentence)) else sentence
            parts.append(self._seen[sentence])
        return self._joiner.join(parts)

    def line(self, line):
        """Translate one line of text or Markdown, keeping list marks, headings and tables."""
        if line.strip().startswith("|"):
            return "|".join(self._padded(cell) for cell in line.split("|"))
        marker = MARKER.match(line).group()
        return marker + self.text(line[len(marker) :])

    def _padded(self, cell):
        body = cell.strip()
        if not body:
            return cell
        start = cell.index(body)
        return cell[:start] + self.text(body) + cell[start + len(body) :]


def join_wrapped_lines(lines):
    """Join lines of one paragraph, for text that was wrapped at a fixed width."""
    result, fence, can_join = [], False, False
    for line in lines:
        is_fence = line.lstrip().startswith(("```", "~~~"))
        plain = bool(line.strip()) and not fence and not is_fence
        plain = plain and not line.lstrip().startswith("|")
        if plain and can_join and not MARKER.match(line).group().strip():
            result[-1] += " " + line.strip()
        else:
            result.append(line)
        can_join = plain and not line.lstrip().startswith("#") and not line.endswith("  ")
        fence = fence != is_fence
    return result


def translate_text(content, translator, join_wrapped=False, progress=None):
    """Plain text or Markdown. Code blocks are left alone."""
    lines = content.split("\n")
    if join_wrapped:
        lines = join_wrapped_lines(lines)
    result, fence = [], False
    for number, line in enumerate(lines, 1):
        is_fence = line.lstrip().startswith(("```", "~~~"))
        if is_fence:
            fence = not fence
        result.append(line if fence or is_fence or line.startswith("    ") else translator.line(line))
        if progress:
            progress(number, len(lines))
    return "\n".join(result)


def translate_subtitles(content, translator, progress=None):
    """SRT or VTT. Numbers, times and headers are copied; only the cue text is translated."""
    lines = content.split("\n")
    result, cue, in_cue = [], [], False

    def flush():
        if not cue:
            return
        plain = [re.sub(r"<[^>]*>|\{\\[^}]*\}", "", line) for line in cue]  # drop styling tags
        if any(line.lstrip().startswith("-") for line in plain):  # one line per speaker
            result.extend(translator.line(line) for line in plain)
        else:
            result.append(translator.text(" ".join(line.strip() for line in plain)))
        cue.clear()

    for number, line in enumerate(lines, 1):
        if TIMING.match(line):
            flush()
            result.append(line)
            in_cue = True
        elif in_cue and line.strip():
            cue.append(line)
        else:
            flush()
            result.append(line)
            in_cue = False
        if progress:
            progress(number, len(lines))
    flush()
    return "\n".join(result)
