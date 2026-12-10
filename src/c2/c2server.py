"""Server C2 demo co kich ban CO DINH, chi loopback, khong nhap lenh tuy y.
Chay server truoc, sau do chay client trong cua so khac cung VM.
Tu dung sau PING -> TIME -> HELLO -> EXIT, hoac het gioi han cho/ket noi.
"""

import socket
import sys

from lab_protocol import receive_line, send_line

HOST = "127.0.0.1"
PORT = 4444
ALLOWED = {"PING", "TIME", "HELLO", "EXIT"}
COMMAND_SEQUENCE = ("PING", "TIME", "HELLO", "EXIT")
ACCEPT_TIMEOUT_SECONDS = 60
IO_TIMEOUT_SECONDS = 10
MAX_CONNECTIONS = 12


def main() -> int:
    if HOST != "127.0.0.1":
        print("[LOI] Demo chi cho phep bind loopback.", file=sys.stderr)
        return 1
    step = 0
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            # Windows: khong chia se port da bind voi process khac.
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                server.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            server.bind((HOST, PORT))
            server.listen(1)
            server.settimeout(ACCEPT_TIMEOUT_SECONDS)
            print(f"[DEMO SERVER] {HOST}:{PORT}; Ctrl+C de dung.")
            print("Kich ban tu dong: " + " -> ".join(COMMAND_SEQUENCE))
            for attempt in range(MAX_CONNECTIONS):
                if step >= len(COMMAND_SEQUENCE):
                    break
                print(f"Cho client ({attempt + 1}/{MAX_CONNECTIONS})...")
                try:
                    connection, address = server.accept()
                except socket.timeout:
                    print("[LOI] Het 60 giay khong co ket noi. Server dung.")
                    return 1
                with connection:
                    connection.settimeout(IO_TIMEOUT_SECONDS)
                    try:
                        with connection.makefile("rb") as reader:
                            beacon = receive_line(reader)
                            if not beacon.startswith("BEACON ") or not beacon[7:].strip():
                                raise ValueError("Ban tin khong phai BEACON demo")
                            command = COMMAND_SEQUENCE[step]
                            if command not in ALLOWED:
                                raise ValueError("Kich ban chua lenh ngoai whitelist")
                            print(f"[+] {address[0]}: {beacon}; gui {command}")
                            send_line(connection, command)
                            result = receive_line(reader)
                            if command == "PING" and result != "PONG":
                                raise ValueError("PING khong nhan duoc PONG")
                            if command == "EXIT" and result != "EXIT":
                                raise ValueError("Client khong xac nhan EXIT")
                            print(f"[<-] {result}")
                            step += 1
                    except (OSError, ValueError, UnicodeError) as error:
                        # Giu nguyen step khi phien loi; socket duoc dong boi with.
                        print(f"[LOI] Bo phien nay, cho ket noi tiep: {error}")
            if step == len(COMMAND_SEQUENCE):
                print("Da hoan tat 4 buoc demo. Server dung.")
                return 0
            print("[LOI] Het gioi han ket noi khi kich ban chua hoan tat.")
            return 1
    except KeyboardInterrupt:
        print("\nDa dung server bang Ctrl+C.")
        return 130
    except OSError as error:
        print(f"[LOI] Khong khoi dong/tiep tuc duoc server: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
