# app/ingestion/parser.py

from __future__ import annotations

import re

from pydantic import BaseModel, Field
from markdown_it import MarkdownIt
from markdown_it.token import Token

from app.schemas.document import Document

# Docs built with attr_list (e.g. newer FastAPI) end headings with an explicit
# anchor: "Request Files { #request-files }". It is markup, not heading text.
HEADING_ATTRIBUTES = re.compile(r"\s*\{\s*[#.][^{}]*\}\s*$")


class CodeBlock(BaseModel):
    language: str | None = None
    content: str


class Section(BaseModel):
    heading_path: list[str] = Field(default_factory=list)
    prose: str = ""
    code_blocks: list[CodeBlock] = Field(default_factory=list)


class MarkdownStructuralParser:
    """
    Converts a normalized Markdown Document into heading-aware Sections.

    Responsibilities:
    - preserve heading hierarchy
    - collect prose under the active heading
    - preserve fenced code blocks separately

    Non-responsibilities:
    - chunk sizing
    - embeddings
    - metadata enrichment
    - persistence
    """

    def __init__(self) -> None:
        self._md = MarkdownIt("commonmark")

    def parse(self, document: Document) -> list[Section]:
        tokens = self._md.parse(document.content)

        sections: list[Section] = []

        heading_path: list[str] = []

        prose_buffer: list[str] = []
        code_blocks: list[CodeBlock] = []

        i = 0

        while i < len(tokens):
            token = tokens[i]

            if token.type == "heading_open":
                self._flush_section(
                    sections=sections,
                    heading_path=heading_path,
                    prose_buffer=prose_buffer,
                    code_blocks=code_blocks,
                )

                level = self._heading_level(token)

                heading_text = ""
                if i + 1 < len(tokens):
                    inline = tokens[i + 1]

                    if inline.type == "inline":
                        heading_text = HEADING_ATTRIBUTES.sub("", inline.content).strip()

                if heading_text:
                    heading_path = self._update_heading_path(
                        heading_path=heading_path,
                        level=level,
                        heading=heading_text,
                    )

                i += 3
                continue

            if token.type == "fence":
                code_blocks.append(
                    CodeBlock(
                        language=self._code_language(token),
                        content=token.content.rstrip(),
                    )
                )

                i += 1
                continue

            if token.type == "code_block":
                code_blocks.append(
                    CodeBlock(
                        language=None,
                        content=token.content.rstrip(),
                    )
                )

                i += 1
                continue

            if token.type == "inline":
                text = token.content.strip()

                if text:
                    prose_buffer.append(text)

                i += 1
                continue

            i += 1

        self._flush_section(
            sections=sections,
            heading_path=heading_path,
            prose_buffer=prose_buffer,
            code_blocks=code_blocks,
        )

        return sections

    @staticmethod
    def _heading_level(token: Token) -> int:
        """
        heading_open token tags are h1, h2, h3, ...
        """

        if not token.tag.startswith("h"):
            return 1

        try:
            return int(token.tag[1:])
        except ValueError:
            return 1

    @staticmethod
    def _update_heading_path(
        heading_path: list[str],
        level: int,
        heading: str,
    ) -> list[str]:
        """
        Example:

        # Tutorial
        ## Request Body
        ### Nested Models

        becomes:

        ["Tutorial"]
        ["Tutorial", "Request Body"]
        ["Tutorial", "Request Body", "Nested Models"]
        """

        if level <= 0:
            level = 1

        new_path = heading_path[: level - 1]

        new_path.append(heading)

        return new_path

    @staticmethod
    def _code_language(token: Token) -> str | None:
        """
        For:

        ```python
        print("hello")
        ```

        markdown-it stores "python" in token.info.
        """

        info = token.info.strip()

        if not info:
            return None

        return info.split()[0]

    @staticmethod
    def _flush_section(
        sections: list[Section],
        heading_path: list[str],
        prose_buffer: list[str],
        code_blocks: list[CodeBlock],
    ) -> None:
        prose = "\n\n".join(prose_buffer).strip()

        if not prose and not code_blocks:
            prose_buffer.clear()
            code_blocks.clear()
            return

        sections.append(
            Section(
                heading_path=list(heading_path),
                prose=prose,
                code_blocks=list(code_blocks),
            )
        )

        prose_buffer.clear()
        code_blocks.clear()


def parse_document(document: Document) -> list[Section]:
    """
    Convenience wrapper for simple usage.
    """

    return MarkdownStructuralParser().parse(document)
