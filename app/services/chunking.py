def chunk_text(text: str, size: int, overlap: int) -> list[str]:
    """Split text into chunks of `size` characters, each repeating the last `overlap`."""
    cleaned = text.strip()
    if not cleaned:
        return []
    chunks: list[str] = []
    for start in range(0, len(cleaned), size - overlap):
        part = cleaned[start : start + size].strip()
        if part:
            chunks.append(part)
        if start + size >= len(cleaned):
            break
    return chunks
