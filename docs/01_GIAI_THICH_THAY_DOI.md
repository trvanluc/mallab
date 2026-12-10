# Giải thích bản sửa — đọc để hiểu và trao đổi với bạn cùng nhóm

## 0. Mục tiêu của bản sửa

Không biến 5 mẫu thành mã độc thật và không thêm dạng thứ sáu. Bản sửa làm rõ ranh giới lab, giảm lỗi khi trình diễn và tạo evidence trung thực. Source gốc được giữ nguyên trong `zip.zip` ngoài gói này. File `03_DIFF_SOURCE.patch` cho thấy thay đổi theo dòng; tài liệu dưới đây giải thích lý do và luồng chạy.

Không khẳng định bản mới chắc chắn dễ decompile hơn bản cũ. `with`, `try/finally`, callback và module phụ vẫn có thể gây khó cho decompiler Python 3.12. Khi output lỗi, dùng bytecode disassembly chứ không âm thầm sửa output rồi gọi là kết quả công cụ.

## 1. Các khái niệm dùng chung

### Path và current directory

Bản cũ dùng `"keylog_demo.txt"`. Đó là tên tương đối: file nằm theo thư mục hiện hành của process, không chắc nằm cạnh `.py`/`.exe`.

Bản mới dùng, ví dụ:

```python
LAB_ROOT = Path(r"C:\malware-lab")
LOG_FILE = LAB_ROOT / "outputs" / "keylogger" / "keylog_demo.txt"
```

`Path` giúp ghép/xử lý đường dẫn; `r"..."` giữ dấu gạch chéo ngược trong chuỗi. `resolve()` chuẩn hóa đường dẫn và giải quyết thành phần liên kết hiện hữu; `is_relative_to(root)` kiểm tra đích nằm dưới gốc lab. `mkdir(parents=True, exist_ok=True)` tạo thư mục cha nếu cần.

Đây không phải lớp sandbox chống đối thủ, không giải quyết toàn bộ race/đặc quyền/junction do người khác sửa. Chạy dưới user lab bình thường, trong VM cô lập; không cho phần mềm không tin cậy cùng sửa thư mục đầu ra.

### with và finally

`with socket...` / `with file...` bảo đảm đóng tài nguyên khi thoát khối, kể cả khi có exception. `finally` là phần dọn dẹp luôn thực hiện sau `try`, ví dụ xóa `.part` hoặc hủy timer. Không phải cứ bắt lỗi là thành công: chương trình phải báo lỗi và trả mã thích hợp.

### Mã thoát

Các mẫu dùng `sys.exit(main())`. Quy ước của bản này: 0 = luồng tương ứng hoàn tất bình thường hoặc người dùng chủ động từ chối trước khi chạy; 1 = lỗi/không hoàn tất; 130 = Ctrl+C ở các nhánh có xử lý. Vì từ chối consent cũng là 0, chỉ nhìn mã thoát không biết demo đã được chạy hay bị hủy: phải xem log/console.

## 2. Downloader

### Bản cũ làm gì?

`requests.get` lấy URL mặc định localhost, nhận toàn bộ `response.content`, rồi ghi `downloaded_file.txt`. Có xử lý lỗi HTTP/kết nối. Chưa khóa redirect, proxy môi trường hoặc dung lượng; đường dẫn đầu ra tương đối.

### Bản mới thay đổi gì?

| Thay đổi | Lý do |
|---|---|
| Đầu ra tuyệt đối trong `outputs\downloader` | Không ghi nhầm Desktop/Documents/current directory |
| Kiểm tra scheme `http`, host đúng chuỗi `127.0.0.1`, không URL user/password | Không cho cấu hình demo trỏ ra host/domain bên ngoài |
| `Session.trust_env = False` | Không tự đưa request localhost qua proxy hoặc lấy `.netrc` từ môi trường |
| `allow_redirects=False` và từ chối HTTP 3xx | Không đi theo Location sang địa chỉ khác |
| `stream=True`, đọc từng chunk | Không nạp toàn bộ file không giới hạn vào RAM |
| Giới hạn 1 MiB | Đủ text giả, tránh tải nhầm dữ liệu lớn |
| Ghi `.part`, xong mới `replace` file đích | Không báo tải thành công khi mới có file tải dở |
| Dọn `.part` trong `finally` | Giảm nhầm lẫn file dở với kết quả thành công |
| Bỏ User-Agent giả trình duyệt | Mẫu học tập không cần giả danh trình duyệt |

### Đọc luồng code

1. `main()` in mục tiêu/đầu ra và gọi `download(URL, OUTPUT_PATH)`.
2. `urlsplit()` tách URL; kiểm tra host/scheme trước khi request.
3. `lab_output_path()` kiểm tra và tạo thư mục đầu ra.
4. `Session` mở HTTP request, kiểm tra status.
5. Vòng `for chunk` cộng số byte, kiểm tra giới hạn, ghi vào file `.part`.
6. Sau khi hoàn tất, `replace()` đưa dữ liệu mới vào tên kết quả. File kết quả cũ chỉ bị thay khi download mới hoàn tất.
7. Lỗi trả `False`, `main()` trả 1. `.part` được dọn nếu có.

**Giới hạn còn lại:** timeout của requests là connect/read timeout, không phải tổng deadline tải. Cùng thư mục đầu ra không hỗ trợ nhiều phiên download chạy đồng thời do dùng chung tên `.part`; chỉ chạy một phiên. File kết quả cũ có thể vẫn còn sau phiên mới thất bại: không lấy sự tồn tại của nó để chứng minh lần mới thành công. Đối chiếu log, thời gian và hash.

### Nhìn gì khi phân tích?

Không chỉ tìm chữ `requests`. Tìm chuỗi liên hệ URL -> gọi HTTP -> lấy dữ liệu -> vòng ghi file -> đường dẫn. Tải file là chức năng hợp pháp ở nhiều ứng dụng; không tự kết luận malware.

## 3. Dropper

### Giữ lại

Blob `EMBEDDED_PAYLOAD_B64` giữ nguyên nội dung text vô hại của bản cũ. Vẫn có bước Base64 decode và ghi ra file.

### Thay đổi

- `DROPPED_FILE_NAME` thành đường dẫn tuyệt đối dưới lab.
- Thêm `lab_text_path()` giới hạn `.txt` và vị trí dưới lab.
- Import `binascii` rõ ràng để bắt lỗi decode.
- `EXECUTE_AFTER_DROP` đổi tên thành `OPEN_AFTER_DROP`.
- `execute_dropped_file()` đổi thành `open_dropped_file()`.
- Bỏ nhánh macOS/Linux vì cấu hình thực nghiệm là Windows 11. Không thêm khả năng thực thi script/PE.
- Thông báo chỉ xác nhận gửi yêu cầu mở file; không khẳng định cửa sổ đã hiển thị thành công.

### Đọc luồng

`main()` -> `decode_payload()` -> `drop()` -> nếu được cấu hình thì `open_dropped_file()`.

`decode_payload()` biến chuỗi Base64 thành bytes gốc; `drop()` ghi bytes vào file; `os.startfile()` nhờ Windows mở `.txt` bằng ứng dụng liên kết. Code payload không được thực thi: ứng dụng xem văn bản chỉ đọc file.

**Cách nói khi bảo vệ:** “Khác Downloader ở chỗ nội dung có sẵn trong chương trình, không cần tải mạng. Nhóm chỉ thả text và mở file để quan sát, không tạo payload độc hại.” Base64 là encoding, không phải mã hóa bảo mật. File cũ bị ghi đè khi chạy lại nên lưu evidence trước phiên mới.

## 4. Keylogger

### Giữ lại

`pynput.keyboard.Listener`, yêu cầu `YES`, console hiển thị, giới hạn 60 giây, log local và ESC. Không thêm gửi log qua mạng hoặc ẩn mình.

### Thay đổi

| Vị trí/khái niệm | Bản mới |
|---|---|
| Cảnh báo | Nói rõ ghi bàn phím toàn hệ thống trong VM |
| Đường dẫn log | `outputs\keylogger\keylog_demo.txt` |
| `on_press()` | Kiểm tra ESC trước khi thao tác ghi |
| Ký tự không có `.char`/`.char=None` | Chuyển tên phím/biểu diễn thành chuỗi, không đưa `None` vào `write()` |
| Timer | Bắt đầu sau `listener.start()`, đặt daemon |
| Kết thúc/lỗi | Hủy timer, yêu cầu dừng listener trong `finally`; lỗi callback/I/O không bị gọi là hoàn thành bình thường |
| Header log | Có thời điểm bắt đầu mỗi phiên |

### Đọc luồng

1. `confirm_consent()` chạy trước khi tạo listener. Nhập khác `YES` thì hủy.
2. `main()` kiểm tra vị trí log, tạo thư mục, ghi header phiên.
3. Tạo `Listener(on_press=on_press)`: mỗi sự kiện phím gọi callback này.
4. Tạo `Timer(60, listener.stop)`: hết thời gian thì yêu cầu listener dừng, kể cả không có phím nào.
5. `listener.start()` chạy phần nghe; `listener.join()` chờ kết thúc và truyền lỗi callback về main khi có.
6. Callback ghi text và in dấu chấm để nhắc đang ghi. ESC trả `False`, không ghi ESC vào log ở bản mới.
7. `finally` dọn timer/listener cả khi Ctrl+C hoặc lỗi.

**Cần hiểu:** đây là yêu cầu dừng có kiểm soát, không phải hệ thống real-time bảo đảm đúng tuyệt đối từng mili giây. Khởi động/thread scheduling có sai số. Không tuyên bố đã kiểm chứng ESC/60 giây trước khi test thật.

Log dùng append để giữ các phiên; khi test từ chối, kiểm tra file không có thay đổi mới thay vì yêu cầu file phải không tồn tại (file có thể từ phiên cũ).

## 5. C2 — thay đổi thiết kế đáng chú ý nhất

### Vấn đề bản cũ

Client đặt socket timeout 5 giây nhưng server gọi `input()` trong khi kết nối đã mở. Người demo giải thích lâu hơn timeout có thể làm client bỏ phiên trước khi server gửi lệnh. Bản cũ cũng coi một lần `recv(1024)` là một bản tin hoàn chỉnh.

### Quyết định của bản mới

**Không giữ menu nhập lệnh thủ công.** Server gửi chuỗi lệnh cố định:

```text
PING -> TIME -> HELLO -> EXIT
```

Đây là lựa chọn để demo dễ lặp lại và không phụ thuộc tốc độ người gõ. Vẫn thể hiện đủ nhận lệnh/trả kết quả; không phải remote shell, không có lệnh hệ thống tùy ý. Nếu nhóm muốn menu thủ công sau này thì phải thiết kế timeout/handshake phù hợp, không chỉ thêm lại `input()` vào chỗ cũ.

### Các file

- `c2client.py`: đối tượng phân tích; beacon và xử lý whitelist.
- `c2server.py`: công cụ test; tự gửi kịch bản và đọc kết quả.
- `lab_protocol.py`: helper dùng chung, không phải mẫu thứ sáu.

### lab_protocol.py giải quyết gì?

TCP truyền luồng bytes: một `sendall()` có thể đến qua nhiều lần đọc. `send_line()` thêm LF, không cho nội dung chứa xuống dòng, giới hạn tổng bản tin 1024 bytes. `receive_line()` dùng buffered `readline()` đọc đến LF và từ chối dòng quá dài/EOF không hoàn chỉnh. Không có giả định một gói = một bản tin.

Helper sẽ thành module ứng dụng riêng trong bản đóng gói; khi phân tích cần đọc nó nếu cần chứng minh framing. Không chỉ xem mỗi `c2client.pyc` rồi bỏ qua helper.

### Luồng một phiên

```text
Client mo TCP 127.0.0.1:4444
  -> BEACON DEMO-AGENT-01 + LF
Server doc beacon
  -> gui lenh whitelist hien tai + LF
Client handle_command()
  -> gui ket qua + LF
Hai ben dong ket noi
Client doi 3 giay roi beacon tiep (neu chua EXIT)
```

- Client: connect timeout 5 giây; I/O timeout 10 giây; tối đa 10 lần thử. Lỗi được in ra, không vòng lặp vô hạn.
- Server: đợi kết nối tối đa 60 giây/lần; tối đa 12 kết nối; I/O timeout 10 giây. Không chờ người nhập trong phiên.
- `with` đóng socket/reader khi lỗi. Server giữ nguyên bước kịch bản nếu phiên thất bại; hết giới hạn thì báo lỗi.
- `handle_command()` vẫn chỉ có PING/TIME/HELLO/EXIT. Không `eval`, `os.system`, subprocess hoặc thực thi chuỗi từ mạng.
- Client trả 0 khi nhận EXIT của kịch bản; nếu hết beacon mà chưa hoàn tất thì trả 1 để không giả vờ demo đã đủ.

**Giới hạn:** không xác thực/mã hóa peer; localhost không phải cơ chế xác thực. Đây không phải giao thức dùng thật. Nếu response cuối bị mất sau khi client gửi, hai bên có thể không đồng thuận đã hoàn tất; không có transaction/replay guarantee. Chỉ chạy một cặp server/client trong VM, lưu log cả hai. TCP thô không tự động tương đương ATT&CK T1071.

## 6. PowerShell

### Giữ lại

Vẫn một script cố định vô hại: in marker demo và lấy ngày giờ. Gọi cùng nội dung bằng hai cách: `-Command` và Base64 UTF-16LE qua `-EncodedCommand`. Vẫn yêu cầu YES. Không hidden window, bypass policy, download hoặc lệnh nhập từ mạng.

### Thay đổi

1. `psexec.py` đổi thành `powershell_demo.py` để tránh nhầm với Sysinternals PsExec.
2. Thêm thiết lập OutputEncoding UTF-8 trước khi script in dữ liệu, giúp lưu log tiếng Việt/locale nhất quán hơn. Đây là thiết lập biểu diễn output, không phải hành vi tấn công.
3. Tìm Windows PowerShell ở đường dẫn hệ thống thay vì chọn executable theo current directory/PATH. Vẫn tin môi trường Windows của VM; không phải chống mọi can thiệp vào environment.
4. Thêm `-NonInteractive` để script cố định không chờ prompt bất ngờ. Console Python vẫn hiển thị, không có `-WindowStyle Hidden`.
5. `subprocess.run()` có timeout 15 giây, capture stdout/stderr và kiểm tra returncode.
6. Lưu `direct_result.txt` và `encoded_result.txt` trong `outputs\powershell`, gồm timestamp, mode, executable, script/argument, stdout/stderr và returncode khi process kết thúc.
7. Nếu lỗi tạo process/timeout, log có trạng thái lỗi; không in “cả hai thành công”. Không tuyên bố đã có output đầy đủ khi timeout.

### Đọc hàm

- `to_encoded_command(script)`: UTF-16LE -> Base64. Không phải obfuscation/né phát hiện trong phạm vi này; nội dung được in rõ.
- `powershell_path()`: tìm file PowerShell của Windows.
- `run_example(executable, mode)`: chạy một cách, giữ bằng chứng, trả bool theo returncode.
- `main()`: xin phép -> chuẩn bị thư mục -> chạy direct rồi encoded -> tổng hợp.

**Giới hạn:** mã thoát 0 không tự chứng minh nội dung đúng; phải đọc stdout. Lỗi sớm trước khi thiết lập UTF-8 có thể hiện ký tự thay thế do `errors='replace'`; xem thêm console/ảnh khi cần. Hai log bị ghi đè mỗi lần chạy nên lưu phiên trước khi chạy lại. Timeout giới hạn process PowerShell cố định đang gọi, không phải sandbox hay cam kết diệt mọi cây tiến trình tùy ý; bản demo không sinh payload/process tùy ý.

## 7. YARA và các file cũ

Điều kiện 5 luật chức năng và luật packer giữ như bản gốc; meta/chú thích được sửa để nói rõ “fingerprint mẫu lab”. Không nâng cấp độ chính xác bằng cách đổi tên mô tả. Các marker trong source mới vẫn được giữ để nhóm có thể đánh giá lại tính tương thích, nhưng chưa chạy YARA trên `.pyc` mới nên không khẳng định match.

Luật packer là dấu tham khảo, không tính thành nhãn chức năng. Không có căn cứ nói nó khớp mọi `.pyc` trích xuất. Trường hợp quét thư viện phụ thuộc cần tách khỏi file ứng dụng; thư viện chứa strings không chứng minh code ứng dụng thực sự sử dụng một chức năng.

Không kèm `.exe`/`.pyc`/decompiled cũ vì chúng không phải kết quả của source sửa. Hash manifest chỉ ghi nguồn đầu vào và kiểm tra tĩnh hiện tại, không chứng minh quan hệ build source -> binary. Nhóm phải build, hash và lưu provenance trong VM.

## 8. Cách tóm tắt với bạn cùng nhóm

“Bản mới giữ 5 mô phỏng vô hại. Thay đổi chính là khóa đầu ra vào lab, giới hạn Downloader ở loopback, làm Keylogger dừng/dọn lỗi rõ hơn, tự động hóa 4 lệnh C2 để tránh chờ nhập, và lưu kết quả PowerShell có returncode. Chúng ta phải build và phân tích lại, không dùng decompiled cũ. Phần YARA vẫn chỉ là fingerprint thử nghiệm. Hiện mới kiểm tra tĩnh, chưa có kết quả VM.”
