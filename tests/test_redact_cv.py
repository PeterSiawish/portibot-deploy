"""
test_redact_cv.py: Unit tests for app/services/hide_pii.py

Tests cover the redact_cv() function, which anonymises personally identifiable
information (PII) from the header region of extracted CV text using local
regex patterns and heuristics (no external calls, no ML model).

Run with: pytest tests/test_redact_cv.py -v
"""

from app.services.hide_pii import redact_cv


# Helper: build realistic CV text for testing


def make_cv(header: str, body: str = "") -> str:
    """
    Combine a header block and a body block into a CV string.
    If no body is provided, a generic technical body is used to ensure
    the body-preservation tests have content to check.
    """
    default_body = (
        "Developed REST APIs using Python.\n"
        "Worked with PostgreSQL databases and Docker containers.\n"
        "Implemented CI/CD pipelines using GitHub Actions.\n"
        "Skills: Python, React, Node.js, AWS, Kubernetes\n"
    )
    return header + "\n" + (body if body else default_body)


# PII redaction: names


class TestNameRedaction:

    def test_full_name_redacted_from_header(self):
        """
        A clearly formatted full name in the header must not appear
        in the redacted output.
        """
        cv = make_cv("John Smith\njohn.smith@email.com\n")
        result, _ = redact_cv(cv)
        assert "John Smith" not in result

    def test_first_name_extracted_correctly(self):
        """
        The returned first_name must be the first word of the name-shaped
        line found in the header.
        """
        cv = make_cv("Alice Johnson\nalice@example.com\n")
        _, first_name = redact_cv(cv)
        assert first_name == "Alice"

    def test_no_name_in_header_returns_default(self):
        """
        When no name-shaped line is found in the header, first_name
        must default to 'User' rather than raising an exception.
        """
        cv = make_cv("https://github.com/someuser\nhttps://myportfolio.com\n")
        _, first_name = redact_cv(cv)
        assert first_name == "User"

    def test_common_section_headings_not_misread_as_name(self):
        """
        Single-word CV section headings (e.g. 'Experience', 'Skills') must
        not be misidentified as a candidate name, even on short CVs where
        the minimum 5-line header window pulls body lines into scope.
        """
        cv = "Experience\nDeveloped REST APIs using Python.\n"
        _, first_name = redact_cv(cv)
        assert first_name == "User"

    def test_digit_containing_line_is_skipped_for_name_detection(self):
        """
        A header line containing digits (e.g. a phone number appearing
        before the name) must never be treated as the name, even though a
        later line may still be correctly identified. ALL CAPS name lines
        are matched (and the extracted first name is normalised to
        title case), which is the heuristic's boundary worth documenting.
        """
        cv = make_cv("+44 7911 123456\nJANE DOE\njane@example.com\n")
        result, first_name = redact_cv(cv)
        assert "7911 123456" not in result
        assert first_name == "Jane"


# PII redaction: emails, URLs, phone numbers


class TestContactDetailRedaction:

    def test_email_redacted_from_header(self):
        """An email address in the header must be anonymised."""
        cv = make_cv("Jane Doe\njane.doe@gmail.com\n")
        result, _ = redact_cv(cv)
        assert "jane.doe@gmail.com" not in result

    def test_url_redacted_from_header(self):
        """A portfolio/social URL in the header must be anonymised."""
        cv = make_cv("Jane Doe\nhttps://github.com/janedoe\n")
        result, _ = redact_cv(cv)
        assert "github.com/janedoe" not in result

    def test_uk_phone_number_redacted(self):
        """
        UK (+44) formatted phone numbers must be redacted. Unlike the prior
        NER-based approach, phonenumbers.PhoneNumberMatcher reliably detects
        this format.
        """
        cv = make_cv("James Brown\njames@email.com\n+44 7911 123456\n")
        result, first_name = redact_cv(cv)
        assert "7911 123456" not in result
        assert isinstance(first_name, str)


# Body preservation: critical for skill analysis


class TestBodyPreservation:

    def test_technical_skills_in_body_preserved(self):
        """
        Technical skills in the CV body must never be touched, since only
        the header region is passed through any redaction pattern.
        """
        cv = make_cv(
            header="Peter Siawish\npeter@email.com\n",
            body="Skills: python, sql, html, css, json, Flask, Django\n",
        )

        result, _ = redact_cv(cv)
        for skill in ["python", "sql", "html", "css", "json", "Flask", "Django"]:
            assert (
                skill in result
            ), f"Technical skill '{skill}' was incorrectly redacted"

    def test_body_content_returned_intact(self):
        """
        The body section must be returned completely unchanged since
        redaction is applied only to the header region.
        """
        body = "Developed scalable backend services using Python and REST APIs.\n"
        cv = make_cv(header="Test User\ntest@email.com\n", body=body)
        result, _ = redact_cv(cv)
        assert body in result


# Header scope:


class TestRedactionScope:

    def test_result_is_a_string(self):
        """redact_cv must always return a string as its first value."""
        cv = make_cv("Test User\ntest@test.com\n")
        result, _ = redact_cv(cv)
        assert isinstance(result, str)

    def test_first_name_is_a_string(self):
        """redact_cv must always return a string as its second value."""
        cv = make_cv("Test User\ntest@test.com\n")
        _, first_name = redact_cv(cv)
        assert isinstance(first_name, str)


# Edge cases:


class TestEdgeCases:

    def test_empty_string_does_not_raise(self):
        """An empty CV string must be handled gracefully without exceptions."""
        result, first_name = redact_cv("")
        assert isinstance(result, str)
        assert first_name == "User"

    def test_header_only_cv_handled(self):
        """A CV with only a header and no body must not raise an exception."""
        cv = "Only Header Line\nno.body@example.com\n"
        result, first_name = redact_cv(cv)
        assert isinstance(result, str)
        assert isinstance(first_name, str)

    def test_very_short_cv_handled(self):
        """A single-line CV must not cause index errors in header calculation."""
        result, first_name = redact_cv("SingleLine")
        assert isinstance(result, str)
        assert isinstance(first_name, str)
