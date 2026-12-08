from textwrap import dedent

from app.ingestion.parser import MarkdownStructuralParser
from app.schemas.document import Document


def make_document(content: str) -> Document:
    return Document(
        source_id="test",
        path="docs/test.md",
        content=dedent(content).strip(),
    )


def test_single_heading_and_prose() -> None:
    parser = MarkdownStructuralParser()
    document = make_document("""
        # Introduction

        Hello world.
        """)

    sections = parser.parse(document)

    assert len(sections) == 1
    assert sections[0].heading_path == ["Introduction"]
    assert sections[0].prose == "Hello world."
    assert sections[0].code_blocks == []


def test_nested_headings() -> None:
    parser = MarkdownStructuralParser()
    document = make_document("""
        # Tutorial

        Intro text.

        ## Request Body

        Request body text.

        ### Nested Models

        Nested model text.
        """)

    sections = parser.parse(document)

    assert len(sections) == 3
    assert sections[0].heading_path == ["Tutorial"]
    assert sections[0].prose == "Intro text."
    assert sections[1].heading_path == ["Tutorial", "Request Body"]
    assert sections[1].prose == "Request body text."
    assert sections[2].heading_path == ["Tutorial", "Request Body", "Nested Models"]
    assert sections[2].prose == "Nested model text."


def test_fenced_code_block() -> None:
    parser = MarkdownStructuralParser()
    document = make_document("""
        # Example

        Use FastAPI like this.

        ```python
        from fastapi import FastAPI

        app = FastAPI()
        ```
        """)

    sections = parser.parse(document)

    assert len(sections) == 1

    section = sections[0]
    assert section.heading_path == ["Example"]
    assert "Use FastAPI like this." in section.prose
    assert len(section.code_blocks) == 1
    assert section.code_blocks[0].language == "python"
    assert "FastAPI()" in section.code_blocks[0].content


def test_multiple_code_blocks() -> None:
    parser = MarkdownStructuralParser()
    document = make_document("""
        # Examples

        First example.

        ```python
        print("one")
        ```

        Second example.

        ```bash
        uvicorn main:app
        ```
        """)

    sections = parser.parse(document)

    assert len(sections) == 1

    section = sections[0]
    assert section.heading_path == ["Examples"]
    assert "First example." in section.prose
    assert "Second example." in section.prose
    assert len(section.code_blocks) == 2
    assert section.code_blocks[0].language == "python"
    assert section.code_blocks[1].language == "bash"


def test_content_before_first_heading() -> None:
    parser = MarkdownStructuralParser()
    document = make_document("""
        Intro before heading.

        # Main

        Main content.
        """)

    sections = parser.parse(document)

    assert len(sections) == 2
    assert sections[0].heading_path == []
    assert sections[0].prose == "Intro before heading."
    assert sections[1].heading_path == ["Main"]
    assert sections[1].prose == "Main content."


def test_heading_replacement_at_same_level() -> None:
    parser = MarkdownStructuralParser()
    document = make_document("""
        # Docs

        Docs content.

        # First

        First content.

        # Second

        Second content.
        """)

    sections = parser.parse(document)

    assert len(sections) == 3
    assert sections[0].heading_path == ["Docs"]
    assert sections[0].prose == "Docs content."
    assert sections[1].heading_path == ["First"]
    assert sections[1].prose == "First content."
    assert sections[2].heading_path == ["Second"]
    assert sections[2].prose == "Second content."


def test_heading_anchor_attributes_are_stripped() -> None:
    parser = MarkdownStructuralParser()
    document = make_document("""
        # Request Files { #request-files }

        ## Optional File Upload { #optional-file-upload }

        Use `File(default=None)`.
        """)

    sections = parser.parse(document)

    assert sections[-1].heading_path == ["Request Files", "Optional File Upload"]
