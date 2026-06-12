import re


def has_section(text: str, section: str) -> bool:
    """Return True if text contains a section header like 'Applications:'"""
    return bool(re.search(rf"(?im)^\s*{re.escape(section)}\s*:\s*$", text))


def extract_section(text: str, section: str) -> str:
    """Return the content block that lives under a section header."""
    match = re.search(rf"(?im)^\s*{re.escape(section)}\s*:\s*$", text)
    if not match:
        return ""
    start = match.end()
    next_sec = re.search(r"(?im)^\s*\w[\w &]+\s*:\s*$", text[start:])
    end = start + next_sec.start() if next_sec else len(text)
    return text[start:end].strip()


def clean_csv_output(text: str) -> str:
    """Strip markdown code fences that LLMs sometimes wrap CSV output in."""
    text = text.strip()
    for fence in ("```csv", "```"):
        if text.startswith(fence):
            text = text[len(fence):]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()
