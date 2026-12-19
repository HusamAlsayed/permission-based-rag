from app.services.chunking import chunk_text


def test_chunks_overlap_and_cover_the_text() -> None:
    assert chunk_text("abcdefghij", size=4, overlap=1) == ["abcd", "defg", "ghij"]
    assert chunk_text("  short  ", size=100, overlap=10) == ["short"]
    assert chunk_text("   ", size=4, overlap=1) == []
