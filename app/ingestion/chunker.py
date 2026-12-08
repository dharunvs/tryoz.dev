"""Heading-aware, structural chunking for Markdown documents."""

from __future__ import annotations

from app.ingestion.parser import MarkdownStructuralParser, Section
from app.schemas.chunk import Chunk, ChunkMetadata, ChunkType
from app.schemas.document import Document


class StructuralChunker:
    """Create bounded prose and code chunks without crossing section boundaries."""

    def __init__(self, max_chars: int = 2_400) -> None:
        if max_chars < 200:
            raise ValueError("max_chars must be at least 200")
        self._max_chars = max_chars
        self._parser = MarkdownStructuralParser()

    def chunk(self, document: Document) -> list[Chunk]:
        chunks: list[Chunk] = []
        for section in self._parser.parse(document):
            chunks.extend(self._prose_chunks(document, section, len(chunks)))
            chunks.extend(self._code_chunks(document, section, len(chunks)))
        return chunks

    def _prose_chunks(self, document: Document, section: Section, start_index: int) -> list[Chunk]:
        if not section.prose:
            return []
        bodies = self._pack_paragraphs(section.prose)
        return [
            self._make_chunk(document, section, body, ChunkType.PROSE, start_index + offset)
            for offset, body in enumerate(bodies)
        ]

    def _code_chunks(self, document: Document, section: Section, start_index: int) -> list[Chunk]:
        chunks: list[Chunk] = []
        for code_block in section.code_blocks:
            for body in self._split_code(code_block.content):
                chunks.append(
                    self._make_chunk(
                        document,
                        section,
                        body,
                        ChunkType.CODE,
                        start_index + len(chunks),
                        language=code_block.language,
                    )
                )
        return chunks

    def _make_chunk(
        self,
        document: Document,
        section: Section,
        body: str,
        chunk_type: ChunkType,
        chunk_index: int,
        language: str | None = None,
    ) -> Chunk:
        heading = " > ".join(section.heading_path)
        content = f"{heading}\n\n{body}" if heading else body
        return Chunk(
            content=content,
            token_count=(len(content) + 3) // 4,
            metadata=ChunkMetadata(
                source_id=document.source_id,
                document_path=document.path,
                library=document.metadata.library,
                version=document.metadata.version,
                heading_path=section.heading_path,
                chunk_type=chunk_type,
                language=language,
                framework=document.metadata.framework,
                runtime=document.metadata.runtime,
                chunk_index=chunk_index,
            ),
        )

    def _pack_paragraphs(self, prose: str) -> list[str]:
        chunks: list[str] = []
        current: list[str] = []
        current_length = 0
        for paragraph in prose.split("\n\n"):
            for piece in self._split_text(paragraph.strip()):
                separator = 2 if current else 0
                if current and current_length + separator + len(piece) > self._max_chars:
                    chunks.append("\n\n".join(current))
                    current = []
                    current_length = 0
                current.append(piece)
                current_length += separator + len(piece)
        if current:
            chunks.append("\n\n".join(current))
        return chunks

    def _split_text(self, text: str) -> list[str]:
        if len(text) <= self._max_chars:
            return [text] if text else []
        words = text.split()
        pieces: list[str] = []
        current: list[str] = []
        current_length = 0
        for word in words:
            if current and current_length + 1 + len(word) > self._max_chars:
                pieces.append(" ".join(current))
                current = []
                current_length = 0
            current.append(word)
            current_length += len(word) + (1 if current_length else 0)
        if current:
            pieces.append(" ".join(current))
        return pieces

    def _split_code(self, code: str) -> list[str]:
        if len(code) <= self._max_chars:
            return [code] if code else []
        pieces: list[str] = []
        current: list[str] = []
        current_length = 0
        for line in code.splitlines(keepends=True):
            if current and current_length + len(line) > self._max_chars:
                pieces.append("".join(current).rstrip())
                current = []
                current_length = 0
            current.append(line)
            current_length += len(line)
        if current:
            pieces.append("".join(current).rstrip())
        return pieces


def chunk_document(document: Document, max_chars: int = 2_400) -> list[Chunk]:
    """Convenience wrapper for the default structural chunking strategy."""
    return StructuralChunker(max_chars=max_chars).chunk(document)
