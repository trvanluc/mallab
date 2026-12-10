"""C2 client demo: loopback, lenh co dinh, gioi han beacon; KHONG remote shell.
Chi chay trong VM lab. Khoi dong c2server.py truoc client.
"""

import datetime
import socket
import sys
import time

from lab_protocol import receive_line, send_line

C2_HOST = "127.0.0.1"
C2_PORT = 4444
AGENT_ID = "DEMO-AGENT-01"
BEACON_INTERVAL = 3
MAX_BEACONS = 10
CONNECT_TIMEOUT_SECONDS = 5
IO_TIMEOUT_SECONDS = 10


def handle_command(cmd: str) -> str:
    cmd = cmd.strip().upper()
    if cmd == "PING":
        return "PONG"
    if cmd == "TIME":
        return datetime.datetime.now().isoformat()
    if cmd == "HELLO":
        return f"agent {AGENT_ID} san sang (DEMO)"
    if cmd == "EXIT":
        return "EXIT"
    return "UNKNOWN_COMMAND (demo chi ho tro: PING/TIME/HELLO/EXIT)"


def beacon_once() -> str:
    if C2_HOST != "127.0.0.1":
        raise ValueError("Demo chi cho phep loopback 127.0.0.1")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(CONNECT_TIMEOUT_SECONDS)
        sock.connect((C2_HOST, C2_PORT))
        sock.settimeout(IO_TIMEOUT_SECONDS)
        with sock.makefile("rb") as reader:
            send_line(sock, f"BEACON {AGENT_ID}")
            command = receive_line(reader)
            print(f"  [C2] Nhan lenh: {command!r}")
            result = handle_command(command)
            send_line(sock, result)
            print(f"  [C2] Tra ket qua: {result}")
            return result


def main() -> int:
    print("[DEMO] C2 client - whitelist, loopback, khong thuc thi lenh he thong.")
    print(f"Dich: {C2_HOST}:{C2_PORT}; toi da {MAX_BEACONS} beacon.")
    completed = 0
    try:
        for index in range(MAX_BEACONS):
            print(f"\n[beacon {index + 1}/{MAX_BEACONS}]")
            try:
                result = beacon_once()
                completed += 1
            except (OSError, ValueError, UnicodeError) as error:
                print(f"  [LOI] Phien khong thanh cong: {error}")
            else:
                if result == "EXIT":
                    print("Nhan EXIT, da dung client.")
                    return 0
            if index + 1 < MAX_BEACONS:
                time.sleep(BEACON_INTERVAL)
    except KeyboardInterrupt:
        print("\nDa dung client bang Ctrl+C.")
        return 130
    print(f"Het gioi han beacon; so phien thanh cong: {completed}/{MAX_BEACONS}.")
    # Khong nhan EXIT cua kich ban chuan => khong danh dau demo chuan da hoan tat.
    return 1


if __name__ == "__main__":
    sys.exit(main())
