from pathlib import Path


def read_utf8(path: Path) -> str:
    data = path.read_bytes()
    text = data.decode()
    crlf = text.replace("\r\n", "\n")
    return crlf.replace("\r", "\n")
