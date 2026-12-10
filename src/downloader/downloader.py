"""Downloader demo: tai file text vo hai tu HTTP loopback vao thu muc lab.
Chi chay trong VM lab da co lap. Khong mo hay thuc thi file tai ve.
Server: python -m http.server 8000 --bind 127.0.0.1 --directory C:\\malware-lab\\samples
"""

import logging
from pathlib import Path
import sys
from urllib.parse import urlsplit

import requests

LAB_ROOT = Path(r"C:\malware-lab")
URL = "http://127.0.0.1:8000/payload.txt"
OUTPUT_PATH = LAB_ROOT / "outputs" / "downloader" / "downloaded_file.txt"
TIMEOUT_SECONDS = 10  # requests: timeout connect/read, KHONG phai tong thoi gian.
MAX_DOWNLOAD_BYTES = 1024 * 1024  # 1 MiB, du cho payload text gia.

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger("downloader")


def lab_output_path(output_path: str | Path) -> Path:
    """Chi chap nhan duong dan nam trong LAB_ROOT; day khong phai sandbox OS."""
    root = LAB_ROOT.resolve()
    output = Path(output_path).resolve()
    if not output.is_relative_to(root) or output == root:
        raise ValueError("Dau ra phai nam trong C:\\malware-lab\\")
    output.parent.mkdir(parents=True, exist_ok=True)
    return output


def download(url: str, output_path: str | Path, timeout: int = TIMEOUT_SECONDS) -> bool:
    temporary = None
    try:
        parts = urlsplit(url)
        if (parts.scheme != "http" or parts.hostname != "127.0.0.1"
                or parts.username is not None or parts.password is not None):
            raise ValueError("Demo chi cho phep HTTP toi 127.0.0.1, khong user/password")
        # Truy cap .port de phat hien port URL khong hop le truoc khi request.
        _ = parts.port
        output = lab_output_path(output_path)
        temporary = output.with_suffix(output.suffix + ".part")

        with requests.Session() as session:
            # Khong dung proxy/.netrc tu moi truong: request phai di truc tiep loopback.
            session.trust_env = False
            logger.info("Dang tai tu %s", url)
            with session.get(url, timeout=timeout, allow_redirects=False, stream=True) as response:
                if 300 <= response.status_code < 400:
                    raise ValueError("Tu choi HTTP redirect trong demo loopback")
                response.raise_for_status()
                total = 0
                with temporary.open("wb") as handle:
                    for chunk in response.iter_content(chunk_size=8192):
                        if not chunk:
                            continue
                        total += len(chunk)
                        if total > MAX_DOWNLOAD_BYTES:
                            raise ValueError("File vuot gioi han 1 MiB")
                        handle.write(chunk)
        # Chi thay file ket qua sau khi tai xong; file .part khong tinh la thanh cong.
        temporary.replace(output)
        logger.info("Da luu %s (%d bytes)", output, total)
        return True
    except (requests.RequestException, OSError, ValueError) as error:
        logger.error("Tai that bai: %s", error)
        return False
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError as error:
                logger.warning("Khong don duoc file .part: %s", error)


def main() -> int:
    print("[DEMO] Downloader - chi loopback, khong thuc thi noi dung.")
    print(f"Dau ra: {OUTPUT_PATH}")
    return 0 if download(URL, OUTPUT_PATH) else 1


if __name__ == "__main__":
    sys.exit(main())
