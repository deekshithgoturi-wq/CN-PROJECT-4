"""Code used by both the server and the client."""
import json
import struct

CHUNK = 4096  # bytes handled at a time


def recv_exact(sock, size):
    """Read exactly 'size' bytes. TCP may deliver data in pieces."""
    data = b""
    while len(data) < size:
        part = sock.recv(min(CHUNK, size - len(data)))
        if not part:
            raise ConnectionError("Connection closed early")
        data += part
    return data


def send_header(sock, info):
    """Send a small dictionary: first its length (4 bytes), then the data."""
    raw = json.dumps(info).encode("utf-8")
    sock.sendall(struct.pack("!I", len(raw)) + raw)


def recv_header(sock):
    length = struct.unpack("!I", recv_exact(sock, 4))[0]
    if length > 65536:
        raise ValueError("Header too large")
    return json.loads(recv_exact(sock, length).decode("utf-8"))
