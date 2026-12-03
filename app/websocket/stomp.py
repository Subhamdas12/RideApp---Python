"""Reading and writing STOMP 1.0-1.2 frames."""

import re
from dataclasses import dataclass, field

MAX_FRAME_SIZE = 64 * 1024  # largest STOMP frame accepted (64 KiB)

_HEADER_END = re.compile(rb"\r?\n\r?\n")
_ESCAPES = {"\\": "\\\\", "\r": "\\r", "\n": "\\n", ":": "\\c"}
_UNESCAPES = {"\\\\": "\\", "\\r": "\r", "\\n": "\n", "\\c": ":"}
_ESCAPE_SEQUENCE = re.compile(r"\\[\\rnc]")

# Header values in these frames are never escaped (STOMP 1.2 spec)
_UNESCAPED_COMMANDS = {"CONNECT", "CONNECTED"}


class StompProtocolError(Exception):
    pass


@dataclass
class Frame:
    command: str
    headers: dict[str, str] = field(default_factory=dict)
    body: str = ""

    def serialize(self) -> str:
        escape = self.command not in _UNESCAPED_COMMANDS
        lines = [self.command]
        for key, value in self.headers.items():
            if escape:
                key, value = _escape(key), _escape(str(value))
            lines.append(f"{key}:{value}")
        if self.body:
            lines.append(f"content-length:{len(self.body.encode('utf-8'))}")
        return "\n".join(lines) + "\n\n" + self.body + "\0"


def _escape(text: str) -> str:
    return "".join(_ESCAPES.get(char, char) for char in text)


def _unescape(text: str) -> str:
    return _ESCAPE_SEQUENCE.sub(lambda m: _UNESCAPES[m.group(0)], text)


class FrameParser:
    """Accumulates incoming data and yields complete frames (a frame may arrive in pieces)."""

    def __init__(self) -> None:
        self._buffer = b""

    def feed(self, data: str) -> list[Frame]:
        self._buffer += data.encode("utf-8")
        frames = []
        while True:
            # End-of-line bytes between frames are heart-beats
            self._buffer = self._buffer.lstrip(b"\r\n")
            if not self._buffer:
                break
            frame = self._next_frame()
            if frame is None:
                break
            frames.append(frame)
        if len(self._buffer) > MAX_FRAME_SIZE:
            raise StompProtocolError("Frame too large")
        return frames

    def _next_frame(self) -> Frame | None:
        header_end = _HEADER_END.search(self._buffer)
        if header_end is None:
            return None

        lines = self._buffer[: header_end.start()].decode("utf-8").split("\n")
        command = lines[0].rstrip("\r")
        escaped = command not in _UNESCAPED_COMMANDS
        headers: dict[str, str] = {}
        for line in lines[1:]:
            line = line.rstrip("\r")
            if ":" not in line:
                raise StompProtocolError(f"Malformed header line: {line!r}")
            key, value = line.split(":", 1)
            if escaped:
                key, value = _unescape(key), _unescape(value)
            headers.setdefault(key, value)  # the first occurrence wins

        body_start = header_end.end()
        content_length = headers.get("content-length")
        if content_length is not None:
            try:
                length = int(content_length)
            except ValueError:
                raise StompProtocolError("Invalid content-length") from None
            if length > MAX_FRAME_SIZE:
                raise StompProtocolError("Frame too large")
            body_end = body_start + length
            if len(self._buffer) <= body_end:
                return None
            if self._buffer[body_end] != 0:
                raise StompProtocolError("Frame body is not followed by NULL")
        else:
            body_end = self._buffer.find(b"\0", body_start)
            if body_end == -1:
                return None

        body = self._buffer[body_start:body_end].decode("utf-8")
        self._buffer = self._buffer[body_end + 1 :]
        return Frame(command, headers, body)
