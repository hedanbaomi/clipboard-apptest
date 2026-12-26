from typing import List


def clean_lines(text: str, *, trim: bool, remove_blank: bool, deduplicate: bool) -> str:
    """Keep the order and original line endings of retained lines."""
    seen = set()
    result: List[str] = []
    for raw in text.splitlines(keepends=True):
        line = raw.splitlines()[0]
        ending = raw[len(line):]
        if trim:
            line = line.strip()
        if remove_blank and not line.strip():
            continue
        if deduplicate:
            if line in seen:
                continue
            seen.add(line)
        result.append(line + ending)
    return "".join(result)
