import re
import phonenumbers

EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

URL_PATTERN = re.compile(
    r"\b(?:https?://|www\.)[^\s,;()<>]+"
    r"|\b(?:linkedin\.com/in|github\.com|gitlab\.com|behance\.net|dribbble\.com)/[^\s,;()<>]+",
    re.IGNORECASE,
)

NAME_LINE_PATTERN = re.compile(r"^[A-Z][a-zA-Z'\-]*(?:\s+[A-Z][a-zA-Z'\-]*){1,3}$")

NON_NAME_HEADER_WORDS = {
    "CURRICULUM VITAE",
    "RESUME",
    "CV",
    "PERSONAL DETAILS",
    "CONTACT DETAILS",
    "CONTACT INFORMATION",
    "PROFILE",
    "ABOUT ME",
    "SUMMARY",
    "EXPERIENCE",
    "WORK EXPERIENCE",
    "EMPLOYMENT HISTORY",
    "EDUCATION",
    "SKILLS",
    "TECHNICAL SKILLS",
    "PROJECTS",
    "OBJECTIVE",
    "REFERENCES",
    "CERTIFICATIONS",
    "ACHIEVEMENTS",
    "INTERESTS",
    "HOBBIES",
    "LANGUAGES",
    "PUBLICATIONS",
    "AWARDS",
    "QUALIFICATIONS",
}

DEFAULT_PHONE_REGION = "GB"


def _redact_name(header):
    """
    Redacts the candidate's name from the header using a heuristic: the first
    non-empty header line consisting of 1-4 title-cased words, with no digits,
    '@', or 'http', is treated as the name. Less robust than NER-based
    detection for non-standard CV layouts (e.g. name not on its own line).
    """
    lines = header.splitlines(keepends=True)
    first_name = "User"
    checked = 0
    for i, raw_line in enumerate(lines):
        stripped = raw_line.strip()
        if not stripped:
            continue
        checked += 1
        if checked > 5:
            break
        if stripped.upper() in NON_NAME_HEADER_WORDS:
            continue
        if "@" in stripped or "http" in stripped.lower() or "www." in stripped.lower():
            continue
        if any(ch.isdigit() for ch in stripped):
            continue
        if NAME_LINE_PATTERN.match(stripped):
            first_name = stripped.split()[0].capitalize()
            lines[i] = raw_line.replace(stripped, "[REDACTED_NAME]", 1)
            break
    return "".join(lines), first_name


def _redact_phones(text, region=DEFAULT_PHONE_REGION):
    matches = list(phonenumbers.PhoneNumberMatcher(text, region))
    for m in reversed(matches):
        text = text[: m.start] + "[REDACTED_PHONE]" + text[m.end :]
    return text


def redact_cv(cv_text: str, header_pct=0.25):
    lines = cv_text.splitlines(keepends=True)

    header_lines = max(5, int(len(lines) * header_pct))

    header = "".join(lines[:header_lines])
    body = "".join(lines[header_lines:])

    # Strict redaction for the top of the CV only, because naive pattern
    # matching against the body could misfire on technical skills/URLs that
    # legitimately belong in a CV's experience section.
    header, first_name = _redact_name(header)
    header = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", header)
    header = URL_PATTERN.sub("[REDACTED_URL]", header)
    # Phone redaction runs last so PhoneNumberMatcher doesn't false-match
    # digit sequences embedded in not-yet-redacted URLs.
    header = _redact_phones(header)

    return header + "\n" + body, first_name
