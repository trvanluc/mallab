"""PowerShell-based execution demo: mot script CO DINH chay bang 2 cach.
Chi trong VM Windows lab. Can YES; khong an, khong bypass, khong tai mang.
Giu stdout/stderr/returncode trong thu muc lab de lam evidence.
"""

import base64
import datetime
import os
from pathlib import Path
import subprocess
import sys

LAB_ROOT = Path(r"C:\malware-lab")
OUTPUT_DIR = LAB_ROOT / "outputs" / "powershell"
PS_SCRIPT = (
    '[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); '
    'Write-Output "[DEMO] PowerShell execution - do an PTMD"; Get-Date'
)
PROCESS_TIMEOUT_SECONDS = 15


def to_encoded_command(script: str) -> str:
    return base64.b64encode(script.encode("utf-16-le")).decode("ascii")


def confirm() -> bool:
    print("[DEMO] PowerShell: mot script co dinh, thuc thi 2 lan de so sanh.")
    print(f"Script: {PS_SCRIPT}")
    print("Khong tai mang, khong an cua so, khong bypass policy.")
    print(f"Evidence ghi vao: {OUTPUT_DIR}")
    return input("Go YES de dong y: ").strip() == "YES"


def powershell_path() -> Path:
    # Tranh goi executable trung ten trong current directory/PATH.
    windows = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    executable = windows / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    if os.name != "nt" or not executable.is_file():
        raise FileNotFoundError("Can Windows PowerShell trong VM Windows")
    return executable


def run_example(executable: Path, mode: str) -> bool:
    argument = PS_SCRIPT if mode == "direct" else to_encoded_command(PS_SCRIPT)
    switch = "-Command" if mode == "direct" else "-EncodedCommand"
    print(f"\n[{mode}] {executable.name} -NoProfile -NonInteractive {switch}")
    print(f"Argument: {argument}")
    print(f"Noi dung script: {PS_SCRIPT}")
    log_path = OUTPUT_DIR / f"{mode}_result.txt"
    # File nay duoc ghi de moi lan test; doi ten/sao luu evidence sau moi lan.
    with log_path.open("w", encoding="utf-8") as log:
        log.write(f"Time: {datetime.datetime.now().isoformat()}\nMode: {mode}\n")
        log.write(f"Executable: {executable}\nScript: {PS_SCRIPT}\nArgument: {argument}\n")
        log.flush()
        try:
            # Script co dinh dat OutputEncoding=UTF-8 truoc khi in du lieu.
            result = subprocess.run(
                [str(executable), "-NoProfile", "-NonInteractive", switch, argument],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=PROCESS_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired:
            log.write("\nSTATUS: TIMEOUT (process bi dung boi subprocess.run)\n")
            print(f"[LOI] Timeout; xem {log_path}")
            return False
        except OSError as error:
            log.write(f"\nSTATUS: START_FAILED {error}\n")
            print(f"[LOI] Khong goi duoc PowerShell: {error}")
            return False
        log.write(f"\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}\n")
        log.write(f"\nReturnCode: {result.returncode}\n")
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    print(f"ReturnCode: {result.returncode}; output/log: {log_path}")
    return result.returncode == 0


def main() -> int:
    if not confirm():
        print("Da huy. Khong chay PowerShell.")
        return 0
    try:
        if not OUTPUT_DIR.resolve().is_relative_to(LAB_ROOT.resolve()):
            raise ValueError("Evidence phai nam trong thu muc lab")
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        executable = powershell_path()
        direct_ok = run_example(executable, "direct")
        encoded_ok = run_example(executable, "encoded")
    except (OSError, ValueError) as error:
        print(f"[LOI] {error}", file=sys.stderr)
        return 1
    if direct_ok and encoded_ok:
        print("Ca hai lan goi tra ma 0. Can doi chieu noi dung output trong log.")
        return 0
    print("[LOI] It nhat mot lan goi khong thanh cong; khong danh dau demo pass.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
