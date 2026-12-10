# Kiểm thử trong VM và lưu bằng chứng

## Trạng thái ban đầu

Tất cả kiểm thử hành vi dưới đây là **CHƯA CHẠY** khi tạo gói. `test_matrix.csv` để nhóm điền kết quả thật. Không chép cột “mong đợi” thành “thực tế”. Nếu lỗi, lưu lỗi và đánh dấu FAIL/BLOCKED, không đổi thành PASS để đủ bảng.

## 1. Điều kiện trước khi chạy

- [ ] VM Windows 11 dùng được, tài khoản lab, không tài khoản/dữ liệu thật.
- [ ] OneDrive/Edge Sync đã ngắt; không đồng bộ thư mục lab ra cloud.
- [ ] Shared Folders/clipboard/drag-and-drop tắt; kiểm tra chuyển USB tự động.
- [ ] Network adapter ngắt sau chuẩn bị; demo chỉ loopback. Host-only vẫn có thể liên lạc host/VM khác nên không gọi là cách ly tuyệt đối.
- [ ] Snapshot trước test, ghi tên snapshot/thời điểm.
- [ ] Đã kiểm tra Python và dependencies bằng output thật.
- [ ] Hello -> PyInstaller -> trích xuất -> đọc source/bytecode đã được kiểm tra, hoặc ghi rõ bước đang bị chặn.
- [ ] Các output cũ đã được sao lưu; không chạy hai phiên cùng mẫu đồng thời.

Dừng ngay nếu thấy kết nối ngoài loopback, log chứa dữ liệu thật hoặc vị trí ghi không đúng lab. Không chạy mẫu trên host để “thử nhanh”.

## 2. Thư mục evidence gợi ý trong VM

```text
C:\malware-lab\evidence\v1\
  environment\
  downloader\
  dropper\
  keylogger\
  c2\
  powershell\
  evaluation\
```

Mỗi mẫu lưu: source/hash; lệnh chạy/build; stdout/stderr hoặc screenshot; file đầu ra (nếu có); returncode; binary/hash; file ứng dụng sau trích xuất; output decompiler thô; bytecode disassembly; ghi chú đối chiếu. Ghi thời điểm bắt đầu/kết thúc và người thực hiện theo cách nhóm thống nhất, không đưa mật khẩu/email cá nhân vào log.

Tạo file text ghi môi trường và build, ví dụ:

```text
sample_id:
version: revised_demo_v1
vm_os:
python_version:
pyinstaller_version:
requests_version:
pynput_version:
extractor_revision_or_hash:
decompiler_revision_or_hash:
build_command:
source_sha256:
exe_sha256:
entry_pyc_sha256:
start_time:
end_time:
exit_code:
observed_output:
result: NOT_RUN / PASS / FAIL / BLOCKED
limitations:
```

Muốn lấy hash, CMD trong VM có thể dùng `certutil -hashfile "duong_dan_file" SHA256`. File `.pyc` không được đọc bằng interpreter sai phiên bản rồi kết luận decompiler hỏng. Không dùng `marshal`/import để chạy file bytecode không tin cậy trên host.

## 3. Kiểm thử từng mẫu

### Downloader

1. Tạo `payload.txt` giả trong `C:\malware-lab\samples\`; server bind 127.0.0.1.
2. Chạy source: mong đợi exit 0, log URL loopback, file ở `outputs\downloader`, nội dung/hash trùng payload. Không còn `.part`.
3. Tắt server rồi chạy lại: mong đợi lỗi kết nối và exit 1, không tạo kết quả mới. File đích cũ có thể còn; kiểm tra timestamp/hash để không nhận nhầm.
4. Cho server không có payload.txt: mong đợi HTTP 404 và exit 1.
5. Muốn test redirect/oversize, dùng bản sao cấu hình hoặc HTTP fixture vô hại trong VM, không dùng URL Internet. Server chỉ loopback; file oversize là text giả hơn 1 MiB. Lưu fixture/lệnh cấu hình cùng evidence. Nếu không làm thì để NOT_RUN, không tuyên bố đã kiểm tra.

### Dropper

1. Chạy source, kiểm tra `.txt` trong `outputs\dropper`, nội dung đúng text nhúng.
2. Quan sát app mặc định mở text; screenshot cửa sổ nếu có. `os.startfile()` thành công không tự chứng minh UI đã hiển thị.
3. Ghi rõ đây là mở text, không thực thi PE/script payload.
4. Nhánh Base64 sai chỉ test trên bản sao biến thể, giữ source chính/hash riêng; không thay blob bằng file thực thi.

### Keylogger

1. Đóng app/tài khoản không liên quan. Chỉ dùng dữ liệu giả trong VM.
2. Nhập khác YES: không có listener; không có thay đổi log cho phiên này.
3. Chạy phiên YES, gõ `LAB_DEMO_123` rồi ESC: mong đợi dừng sớm, marker giả có trong log, ESC không bị ghi ở bản mới.
4. Chạy phiên YES, không gõ phím, chờ đủ khoảng 60 giây: listener phải tự dừng. Đo thời gian thực, không đòi chính xác từng mili giây.
5. Sau khi dừng, gõ marker giả khác và kiểm tra không được append vào log.
6. Ghi rõ listener toàn hệ thống VM; không mô tả là chỉ ghi trong Notepad/console.

### C2

1. Server trước, client sau; quay/chụp cả hai console.
2. Mong đợi 4 phiên: PING/PONG, TIME/ngày giờ, HELLO/chuỗi demo, EXIT/EXIT; cả hai tự dừng và exit 0.
3. Client khi chưa mở server: lỗi có thông báo, số lần thử giới hạn, kết thúc exit 1 nếu không hoàn tất.
4. Server khi không có client: khoảng 60 giây rồi dừng exit 1.
5. Ngắt một bên giữa phiên bằng Ctrl+C: bên còn lại không treo vô hạn, có lỗi/kết thúc theo giới hạn; lưu output thực tế. Không yêu cầu PASS nếu chưa đo đúng.
6. Kịch bản chuẩn không gửi lệnh lạ. Muốn test whitelist/framing cần một harness vô hại riêng chỉ loopback trong VM; chưa có harness trong gói. Giữ NOT_RUN nếu không thử, không tự tạo remote shell để test.

### PowerShell

1. Từ chối YES: không chạy PowerShell, không thay đổi log của phiên.
2. Đồng ý YES: quan sát script/argument in rõ; kiểm tra cả hai log `direct_result.txt`, `encoded_result.txt`.
3. Mỗi log phải có stdout marker + thời gian, stderr thực tế và ReturnCode. Không bắt buộc Get-Date giống tuyệt đối giữa hai lần vì chạy vào thời điểm khác nhau.
4. Lưu hash/log/ảnh trước lần chạy tiếp vì tên log cố định và được ghi đè.
5. Test timeout/start-failure chỉ trên biến thể vô hại có ghi nhãn, không thay bằng script tùy ý/ẩn/mạng. Nếu không test thì ghi NOT_RUN.

## 4. Build, trích xuất và phân tích

Thực hiện lại toàn bộ trên bản sửa, không dùng binary/decompiled trong ZIP gốc.

1. Build console bằng PyInstaller; giữ log và phiên bản.
2. Chạy `.exe` trong VM với cùng checklist, không mặc định source pass thì `.exe` pass.
3. DIE/PE-bear: ghi lớp PE/đóng gói, không lấy imports bootloader làm bằng chứng trực tiếp của Python.
4. Ghidra: giải thích lớp native/bootloader; không hứa hiển thị source Python.
5. Trích archive -> xác định `.pyc` ứng dụng; riêng C2 đọc thêm `lab_protocol.pyc` nếu được thu vào gói.
6. Decompile; giữ nguyên output thô và stderr. Header ghi Python 3.12 không đủ chứng minh khôi phục đúng.
7. Nếu source phục hồi sai/thiếu: dùng pycdas hoặc `dis` bằng interpreter tương thích bên trong VM. Không chạy mẫu chỉ để đọc bytecode.
8. Đối chiếu ít nhất 2-3 đoạn logic cho mỗi mẫu. Mỗi kết luận có vị trí source/bytecode và lời giải thích, không chỉ ảnh strings.

Bảng đối chiếu gợi ý:

| Mẫu | Logic source gốc | Logic decompiled còn giữ | Phần sai/thiếu | Bytecode bổ sung | Nhận định và giới hạn |
|---|---|---|---|---|---|
| Điền sau thực nghiệm | | | | | |

Không chỉnh output thô rồi gọi là công cụ khôi phục. Nếu viết phiên bản tái dựng thủ công, đặt tên/nhãn riêng.

## 5. YARA và đánh giá

- Ghi rõ đầu vào: PE ngoài, `.pyc` ứng dụng, module helper hay text disassembly. Không trộn các tầng trong một kết quả.
- Chạy lại rules trên bản mới trong VM. Gói chưa biên dịch/kiểm thử YARA trên CLI.
- Luật hiện tại là fingerprint có marker/tên riêng. Kết quả 5/5 trên mẫu gốc không chứng minh chức năng tổng quát.
- Tách `PyInstaller_Packer_Generic` khỏi ma trận chức năng.
- Khi một luật khớp file thư viện, ghi đúng file và không quy ngay cho ứng dụng.
- Có thể tạo biến thể đổi tên/banner nhưng giữ chức năng; hash và ghi nhãn riêng. Nếu luật mất match, báo trung thực.
- “File sạch” không tự đồng nghĩa nhãn âm của chức năng. Một app hợp pháp tải file vẫn có chức năng tải. Định nghĩa nhãn hành vi trước khi tính TP/FP/FN/TN; tránh lẫn phát hiện chức năng với phát hiện malware.
- Không bịa precision/recall/F1. Nếu không có tập phù hợp, trình bày bảng quan sát và giới hạn thay vì tuyên bố độ chính xác tổng quát.

## 6. Khi hoàn tất một phiên

Dừng client/server/listener/HTTP server; sao lưu evidence qua quy trình chuyển dữ liệu được kiểm soát khi không còn mẫu chạy; chỉ lấy file text/ảnh cần thiết, không mở payload trên host. Giữ thư mục version để không trộn build. Snapshot phục hồi VM không thay thế backup evidence ngoài phần đĩa bị rollback.
