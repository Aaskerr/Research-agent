from __future__ import annotations

from literature_backend.schemas.fulltext import TextChunk


class TextChunker:
    def split(
        self,
        paper_id: str,
        content: str,
        chunk_size: int,
        chunk_overlap: int,
    ) -> list[TextChunk]:
        normalized = " ".join(content.split())
        if not normalized:
            return []

        chunks: list[TextChunk] = []
        cursor = 0
        index = 1
        step = max(chunk_size - chunk_overlap, 1)

        while cursor < len(normalized):
            end = min(cursor + chunk_size, len(normalized))
            text = normalized[cursor:end].strip()
            if text:
                chunks.append(
                    TextChunk(
                        id=f"{paper_id}_chunk_{index}",
                        paper_id=paper_id,
                        text=text,
                        section="full_text",
                        start_char=cursor,
                        end_char=end,
                    )
                )
                index += 1
            if end >= len(normalized):
                break
            cursor += step
        return chunks
