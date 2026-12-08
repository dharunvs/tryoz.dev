from app.ingestion.chunker import StructuralChunker
from app.schemas.chunk import ChunkType
from app.schemas.document import Document


def test_structural_chunker_preserves_headings_and_code() -> None:
    document = Document(
        source_id="fastapi",
        path="docs/example.md",
        content="""# Dependency Injection

Use `Depends` to inject a dependency.

```python
from fastapi import Depends
```
""",
    )

    chunks = StructuralChunker().chunk(document)

    assert [chunk.metadata.chunk_type for chunk in chunks] == [ChunkType.PROSE, ChunkType.CODE]
    assert chunks[0].metadata.heading_path == ["Dependency Injection"]
    assert chunks[0].content.startswith("Dependency Injection\n\n")
    assert "Depends" in chunks[1].content
    assert chunks[1].metadata.language == "python"


def test_structural_chunker_splits_long_prose_without_crossing_sections() -> None:
    document = Document(
        source_id="fastapi",
        path="docs/example.md",
        content="# One\n\n" + ("word " * 120) + "\n\n# Two\n\nSecond section.",
    )

    chunks = StructuralChunker(max_chars=200).chunk(document)

    assert all(len(chunk.content) <= 210 for chunk in chunks)
    assert {tuple(chunk.metadata.heading_path) for chunk in chunks} == {("One",), ("Two",)}
