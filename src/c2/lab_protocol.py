"""Giao thuc text demo: 1 dong UTF-8/ban tin, ket thuc bang LF, toi da 1024 bytes.
Dung chung cho client/server. KHONG phai giao thuc C2 an toan cho moi truong that.
"""

MAX_LINE_BYTES = 1024


def send_line(sock, text: str) -> None:
    if "\n" in text or "\r" in text:
        raise ValueError("Ban tin khong duoc chua ky tu xuong dong")
    data = (text + "\n").encode("utf-8")
    if len(data) > MAX_LINE_BYTES:
        raise ValueError("Ban tin qua dai")
    sock.sendall(data)


def receive_line(reader) -> str:
    # reader la socket.makefile('rb'); readline xu ly TCP bi chia/ghop goi.
    data = reader.readline(MAX_LINE_BYTES + 1)
    if not data:
        raise ConnectionError("Peer da dong ket noi truoc khi gui ban tin")
    if len(data) > MAX_LINE_BYTES or not data.endswith(b"\n"):
        raise ValueError("Ban tin qua dai hoac chua co ky tu ket thuc dong")
    return data[:-1].decode("utf-8", errors="strict")
