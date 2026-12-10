# Bộ mô phỏng 5 chức năng — bản sửa v1

## 1. Đọc trước

Đây là bản sửa từ `zip.zip` do nhóm cung cấp, không phải báo cáo kết quả thực nghiệm. Giữ phạm vi 5 chức năng: Downloader, Dropper, Keylogger, C2, PowerShell-based execution. Không có persistence, remote shell, chạy ẩn hoặc payload độc hại.

**Chỉ chạy các mẫu trong VM Windows 11 của lab đã cô lập và có snapshot. Không chạy mẫu trên máy thật.** Keylogger nghe bàn phím toàn hệ thống trong VM sau khi đồng ý, không chỉ cửa sổ chương trình; tuyệt đối chỉ dùng dữ liệu giả.

Bản gốc `zip.zip` không bị sửa. Bản này KHÔNG mang theo `.exe`, `.pyc`, output decompiler cũ: source đã thay đổi nên các file đó phải được build/trích xuất lại. Không trộn bằng chứng của hai phiên bản.

Đường dẫn đầu ra mẫu cố định dưới `C:\malware-lab\outputs\`. Các kiểm tra đường dẫn trong source là ràng buộc ứng dụng, không phải sandbox bảo mật của Windows.

## 2. Bên trong gói

```text
revised_demo_v1/
  README_VI.md
  src/
    downloader/downloader.py
    dropper/dropper.py
    keylogger/keylogger.py
    c2/c2client.py
    c2/c2server.py
    c2/lab_protocol.py
    powershell/powershell_demo.py
  rules/all_rules.yar
  samples/payload.txt
  docs/01_GIAI_THICH_THAY_DOI.md
  docs/02_KIEM_THU_VA_EVIDENCE.md
  docs/03_DIFF_SOURCE.patch
  docs/test_matrix.csv
  tools/static_validate.py
  validation/static_validation.json
  validation/original_archive_sha256.txt
```

- Muốn hiểu code: đọc `docs/01_GIAI_THICH_THAY_DOI.md` trước.
- Muốn kiểm thử/chụp evidence: dùng `docs/02_KIEM_THU_VA_EVIDENCE.md`.
- Muốn xem từng dòng khác source cũ: mở `docs/03_DIFF_SOURCE.patch` như văn bản. Không cần áp patch, source mới đã có sẵn.
- `validation/static_validation.json` chỉ ghi kết quả kiểm tra tĩnh; không phải kết quả demo.

## 3. Các thay đổi chính

1. Downloader/Dropper/Keylogger ghi dưới thư mục lab, không phụ thuộc current directory.
2. Downloader chỉ HTTP `127.0.0.1`, tắt proxy môi trường, từ chối redirect, giới hạn tải 1 MiB.
3. Dropper đổi cách gọi từ “thực thi payload” thành “mở file text”; giữ nguyên blob vô hại.
4. Keylogger giữ consent/60 giây, xử lý ESC trước khi ghi, thêm xử lý lỗi/dọn timer.
5. C2 chuyển từ nhập lệnh thủ công sang kịch bản cố định `PING -> TIME -> HELLO -> EXIT`, tránh chờ người gõ làm timeout. Có xử lý dòng TCP và đóng kết nối khi lỗi.
6. PowerShell đổi tên `psexec.py` thành `powershell_demo.py`, kiểm tra return code, timeout, lưu stdout/stderr vào log.
7. YARA giữ điều kiện cũ, chỉ sửa chú thích/meta để nói đúng phạm vi fingerprint mẫu lab. Chưa có kết quả quét bản mới.

## 4. Chuẩn bị và chuyển vào VM

1. Khi chưa chạy mẫu, kiểm tra VM không dùng tài khoản/dữ liệu thật, OneDrive/Edge Sync đã ngắt.
2. Chuyển gói source và công cụ cần thiết vào VM bằng quy trình lab đã thống nhất; hoàn tất chuyển trước khi cô lập. Không bật lại chia sẻ chỉ để lấy log trong lúc mẫu đang chạy.
3. Đặt bản sửa ở `C:\malware-lab\revised_demo_v1\` trong VM.
4. Tắt Shared Folders, clipboard, drag-and-drop; ngắt network adapter khi đã chuẩn bị đủ. Loopback vẫn hoạt động. Tạo snapshot trước thực nghiệm.
5. Không mở bất kỳ `.exe` cũ nào trên host. Không tắt AV hoặc thử né phát hiện để ép demo chạy; nếu bị chặn thì lưu thông báo và ghi nhận giới hạn.

Các lệnh sau là **CMD trong VM**, không phải lệnh để chạy trên host. Không cần cài RTK vào VM chỉ để làm lab.

### Kiểm tra môi trường, chưa chạy mẫu

```bat
python --version
python -m pip show requests pynput pyinstaller
```

Đích lịch sử là Python 3.12.x. Chỉ xác nhận phiên bản khi có output thật. Nếu thiếu dependency, cài trong giai đoạn chuẩn bị rồi cô lập/snapshot lại; không tự đổi toàn bộ công cụ lên bản mới nhất. Đừng coi file manifest tĩnh đi kèm là phiên bản phần mềm trên VM.

### Tạo payload giả

Gói đã có `samples\payload.txt`. Trong VM, tạo `C:\malware-lab\samples\` và sao chép file đó vào đây. Đây là text giả, không phải chương trình thực thi.

### Chạy source sau khi kiểm tra an toàn

Downloader cần hai cửa sổ CMD:

```bat
python -m http.server 8000 --bind 127.0.0.1 --directory C:\malware-lab\samples
```

Cửa sổ còn lại:

```bat
python C:\malware-lab\revised_demo_v1\src\downloader\downloader.py
```

Các mẫu riêng lẻ:

```bat
python C:\malware-lab\revised_demo_v1\src\dropper\dropper.py
python C:\malware-lab\revised_demo_v1\src\keylogger\keylogger.py
python C:\malware-lab\revised_demo_v1\src\powershell\powershell_demo.py
```

Chạy từng mẫu, không chạy tất cả đồng thời. Với Keylogger/PowerShell, nhập khác `YES` để kiểm tra từ chối trước khi thử phiên được đồng ý.

C2 cần hai cửa sổ CMD, server trước:

```bat
python C:\malware-lab\revised_demo_v1\src\c2\c2server.py
```

Cửa sổ thứ hai:

```bat
python C:\malware-lab\revised_demo_v1\src\c2\c2client.py
```

Server tự gửi 4 lệnh, không còn nhập lệnh bằng tay. Sau EXIT, cả hai kết thúc. Nếu server đợi quá 60 giây không có kết nối, nó dừng có thông báo; khởi động lại server trước phiên test mới. Nếu cổng bận, kiểm tra process lab đang giữ cổng, không tùy tiện dừng process khác.

Muốn xem mã thoát CMD, ngay sau khi chương trình kết thúc:

```bat
echo %ERRORLEVEL%
```

Mã 0 chỉ là kết quả xử lý của chương trình, không thay thế việc đối chiếu nội dung file/log và hành vi.

## 5. Build lại trong VM

Chỉ build sau khi đã thử hello và kiểm tra source. Dùng thư mục build mới; nếu đã có kết quả cùng tên thì sao lưu trước, không ghi đè evidence cũ. Ví dụ cho Downloader:

```bat
python -m PyInstaller --onefile --console --noupx --name downloader --distpath C:\malware-lab\build-v1\dist --workpath C:\malware-lab\build-v1\work\downloader --specpath C:\malware-lab\build-v1\spec C:\malware-lab\revised_demo_v1\src\downloader\downloader.py
```

Làm tương tự cho bảng sau, đổi `--name`, thư mục `--workpath` và đường dẫn source tương ứng:

| --name | Source dưới revised_demo_v1 | Mẫu phân tích |
|---|---|---|
| downloader | src\downloader\downloader.py | Có |
| dropper | src\dropper\dropper.py | Có |
| keylogger | src\keylogger\keylogger.py | Có |
| c2client | src\c2\c2client.py | Có |
| powershell_demo | src\powershell\powershell_demo.py | Có |

`c2server.py` là công cụ phục vụ test, không cần đóng gói thành mẫu thứ sáu. `lab_protocol.py` phải được giữ cạnh client/server; PyInstaller cần thu được module này khi build client. Xác nhận qua build log và lần chạy `.exe` trong VM, không mặc định là đã thành công.

PyInstaller one-file có thể tạo thư mục tạm `_MEI...`; đây là cơ chế runtime, khác với đường dẫn đầu ra do chương trình lab chủ động ghi. Không tắt console.

Ghi lại phiên bản, lệnh build, SHA-256 của `.exe` và source. Trích xuất bản `.exe` mới bằng công cụ hiện có trong VM, lưu mỗi mẫu/mỗi phiên ở thư mục phân tích mới. Không tái sử dụng output decompiler cũ để minh họa source mới.

## 6. Trạng thái xác minh

Đọc `validation/static_validation.json` để biết chính xác kiểm tra nào đã chạy. Chương trình kiểm tra tĩnh chỉ đọc/compile cú pháp source, không import hoặc thực thi mẫu.

**Chưa chạy trên VM:** source, `.exe`, cơ chế ESC/timer, trao đổi C2, PowerShell thực tế, PyInstaller, trích xuất, decompile/disassembly, YARA và đo chỉ số. Checklist có trạng thái `NOT_RUN`, để nhóm điền sau thực nghiệm.

Không viết “khôi phục hoàn chỉnh”, “5/5 thành công” hoặc “phát hiện mã độc chính xác” trước khi có bằng chứng tương ứng. Nếu decompiler chỉ khôi phục một phần, giữ output thô, phân tích bytecode cho đoạn lỗi và ghi rõ giới hạn.
