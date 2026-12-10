"""Dropper demo: payload text NHUNG SAN -> Base64 decode -> ghi -> mo .txt.
Chi chay trong VM Windows lab. Khong tai mang, khong thuc thi ma payload.
Base64 la bieu dien du lieu, khong phai ma hoa bao mat.
"""

import base64
import binascii
import logging
import os
from pathlib import Path
import sys

LAB_ROOT = Path(r"C:\malware-lab")
EMBEDDED_PAYLOAD_B64 = (
    "RGF5IGxhIG5vaSBkdW5nIG1vIHBob25nIGN1YSBwYXlsb2FkLgpOb2kgZHVuZyBuYXkgaG9hbiB0"
    "b2FuIHZvIGhhaSB2YSBjaGkgZHVuZyBjaG8gbXVjIGRpY2ggaG9jIHRhcC4K"
)
DROPPED_FILE_NAME = LAB_ROOT / "outputs" / "dropper" / "dropped_payload.txt"
OPEN_AFTER_DROP = True  # Mo van ban bang ung dung mac dinh, KHONG chay payload code.

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger("dropper")


def lab_text_path(path: str | Path) -> Path:
    root = LAB_ROOT.resolve()
    output = Path(path).resolve()
    if not output.is_relative_to(root) or output.suffix.lower() != ".txt":
        raise ValueError("Demo chi ghi/mo file .txt trong C:\\malware-lab\\")
    return output


def decode_payload(encoded: str) -> bytes:
    try:
        return base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as error:
        logger.error("Base64 khong hop le: %s", error)
        return b""


def drop(payload: bytes, output_path: str | Path) -> bool:
    if not payload:
        logger.error("Payload rong, khong ghi file")
        return False
    try:
        output = lab_text_path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(payload)
        logger.info("Da ghi %s (%d bytes)", output, len(payload))
        return True
    except (OSError, ValueError) as error:
        logger.error("Ghi file that bai: %s", error)
        return False


def open_dropped_file(path: str | Path) -> bool:
    try:
        output = lab_text_path(path)
        if not output.is_file():
            raise FileNotFoundError(output)
        if os.name != "nt":
            raise OSError("Buoc mo file nay chi danh cho VM Windows")
        os.startfile(str(output))
        # startfile chi xac nhan yeu cau mo da duoc gui, khong xac nhan UI da hien.
        logger.info("Da gui yeu cau mo file text: %s", output)
        return True
    except (OSError, ValueError) as error:
        logger.error("Mo file that bai: %s", error)
        return False


def main() -> int:
    print("[DEMO] Dropper - payload nhung vo hai, chi ghi/mo van ban.")
    payload = decode_payload(EMBEDDED_PAYLOAD_B64)
    if not drop(payload, DROPPED_FILE_NAME):
        return 1
    if OPEN_AFTER_DROP and not open_dropped_file(DROPPED_FILE_NAME):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
