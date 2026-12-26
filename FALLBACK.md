# Tự chuyển giữa ChatGPT và AI Cheap trên Windows và macOS

Chế độ này ưu tiên tài khoản ChatGPT cho Codex CLI và Codex chạy cục bộ trong ứng dụng ChatGPT. Proxy áp dụng cho các chat cũ và mới dùng nhà cung cấp mặc định OpenAI trong cùng thư mục cấu hình. Không áp dụng cho ChatGPT trên web, Chat thông thường, tác vụ trên đám mây hoặc cấu hình chọn nhà cung cấp riêng.

**Chọn một chế độ.** Nếu muốn tự chuyển khi hết hạn mức, chỉ làm theo trang này. Trình cài `setup-codex.py` trong README đặt AI Cheap làm mặc định.

## Chọn dịch vụ trên nút nổi

Sau khi cài, nút nổi độc lập xuất hiện gần góc dưới bên trái màn hình và tự mở khi đăng nhập. Nút có thể hiện cả khi bạn dùng app khác. Kéo nút để đổi vị trí, bấm **Thu nhỏ** để giữ lại một chấm. Bấm chấm để mở rộng. Bấm phải để xem menu khi thu nhỏ.

Chọn một nhóm, chọn công việc, sau đó chọn dịch vụ. Ví dụ: **Lập trình → Viết & sửa code → AI Cheap** và **Game & thiết kế → Ảnh, sprite & texture → ChatGPT**. Mỗi lần chọn được lưu ngay cho các yêu cầu tiếp theo trên máy này. Dòng “Gần nhất” là trạng thái HTTP chung của proxy.

| Nhóm | Các mục tùy chỉnh độc lập |
|---|---|
| Lập trình | Code, debug, review, test/build, Git |
| Game & thiết kế | Unity Editor/MCP, game design, UI/UX, ảnh/sprite, model 3D, video/animation, nhạc/SFX |
| Công việc | Đọc ảnh, web, tài liệu, file, kế hoạch, chat khác |

| Chế độ | Cách xử lý |
|---|---|
| Auto (mặc định) | Ưu tiên ChatGPT, chuyển AI Cheap khi ChatGPT báo hết quota. |
| ChatGPT | Chỉ ChatGPT, kể cả khi hết quota. |
| AI Cheap | Chỉ AI Cheap cho yêu cầu chat đủ điều kiện. |
| Auto ngược | Ưu tiên AI Cheap. Thử ChatGPT nếu AI Cheap trả 429, 5xx hoặc lỗi kết nối trước khi nhận phản hồi. Không thử lại giữa luồng hoặc khi sai khóa. Hai dịch vụ có thể cùng tính phí nếu mất kết nối. |

Ba lựa chọn nhanh ghi đè toàn bộ 18 mục. **Code AI Cheap • Asset ChatGPT** dành ChatGPT cho ảnh, 3D, video và âm thanh. **Tiết kiệm** dùng thêm ChatGPT cho phân tích ảnh, web, UI, kế hoạch, game design và review. Các mục còn lại dùng AI Cheap. **Auto cho tất cả** trả mọi mục về Auto.

Proxy phân loại bằng từ khóa Việt/Anh trong tin nhắn mới nhất. Một lượt hỗn hợp có thể bị phân loại sai. Tách yêu cầu hoặc thêm tiền tố `[gpt]`, `[cheap]`, `[auto]`, `[reverse]` để chọn trực tiếp. Ví dụ `[gpt] tạo sprite cá vàng`. Dùng `[asset]` để chọn theo cấu hình ảnh. Menu định tuyến yêu cầu tới mô hình, không đổi dịch vụ của từng plugin và không cấp thêm quyền tạo hình, âm thanh hoặc video.

## Trước khi cài

1. Cài [Python 3.14](https://www.python.org/downloads/) có `compression.zstd` và Tk và ứng dụng ChatGPT hoặc Codex CLI. Trên macOS, dùng bản Python cài ổn định, tránh môi trường tạm.
2. Đăng nhập Codex bằng ChatGPT và thử gửi một tin. Cần khóa [AI Cheap](https://console.aicheap.io/) có quyền dùng model tương ứng. Chế độ này yêu cầu đăng nhập ChatGPT, không dùng khóa OpenAI API.
3. Thoát hẳn ứng dụng và các tiến trình Codex đang làm việc. Trên macOS dùng Cmd+Q. Trên Windows chọn Quit ở khay hệ thống nếu đóng cửa sổ vẫn để app chạy nền.
4. Tải [ZIP của repo](https://github.com/trungdlp/aicheap-setup/archive/refs/heads/main.zip), giải nén và mở terminal trong thư mục chứa `setup-router.py`. Hoặc dùng Git như bên dưới. Không cần quyền quản trị.

**Dữ liệu và chi phí.** Chỉ dùng trên máy cá nhân tin cậy. Proxy nhận yêu cầu và thông tin xác thực ChatGPT qua HTTP trên 127.0.0.1, rồi kết nối HTTPS tới ChatGPT. Khi chuyển, AI Cheap nhận nội dung yêu cầu, có thể gồm lịch sử, mã nguồn, tệp và kết quả công cụ. Proxy dùng khóa AI Cheap riêng, không chuyển tiếp tiêu đề xác thực ChatGPT. AI Cheap có thể tính phí. Không bật nếu dữ liệu của bạn không được phép gửi cho bên thứ ba. Không sao chép thư mục .codex, khóa hay phiên đăng nhập giữa các máy.

## Cài nhanh từ ZIP

- Windows: mở `Install-Windows.cmd`. Nếu thiếu Python Launcher, dùng lệnh thủ công bên dưới.
- macOS: trong Terminal ở thư mục đã giải nén, chạy `bash Install-Mac.command`. Lệnh gọi Python 3.14. Nếu dùng Python từ Homebrew hãy cài cả Tk tương ứng hoặc dùng bản từ python.org.
- Máy đã dùng bản router trong repo: thoát Codex, dùng lệnh uninstall bên dưới rồi cài bản mới. Các lựa chọn vẫn nằm ở `~/.codex/aicheap-router/routes.json`. Không cài chồng lên bản proxy viết riêng.
- Nếu gặp lỗi, chạy lệnh status bên dưới. Nếu kiểm tra thành công mà không thấy nút, kiểm tra `py -3.14 -m tkinter` hoặc `python3.14 -m tkinter` rồi đăng xuất và đăng nhập lại máy.

## Windows PowerShell

Nếu đã tải ZIP, bỏ qua hai dòng đầu.

```powershell
git clone https://github.com/trungdlp/aicheap-setup.git
cd aicheap-setup
py -3.14 setup-router.py install
py -3.14 setup-router.py status
```

Nếu máy không có lệnh `py`, dùng `python` sau khi kiểm tra phiên bản. Trình cài tạo shortcut **AI Cheap Codex Router** trong Startup của người dùng, chạy ẩn bằng pythonw.exe khi đăng nhập.

## macOS Terminal

Nếu đã tải ZIP, bỏ qua hai dòng đầu.

```sh
git clone https://github.com/trungdlp/aicheap-setup.git
cd aicheap-setup
python3.14 setup-router.py install
python3.14 setup-router.py status
```

Chạy trong phiên đăng nhập đồ họa của chính bạn, không dùng sudo. Trình cài tạo `~/Library/LaunchAgents/io.aicheap.codex-router.plist` và nạp bằng launchctl. Nếu macOS hỏi quyền chạy nền, hãy cho phép.

## Kiểm tra

- Nhập khóa khi được hỏi, ký tự sẽ không hiện. Trình cài ưu tiên tệp khóa hiện có, sau đó mới lấy biến môi trường `AICHEAP_API_KEY` hoặc hỏi bạn. Tệp khóa dạng văn bản được lưu tại `~/.codex/aicheap-api-key`. Nếu có `CODEX_HOME`, dùng đúng thư mục đó trong mọi lần chạy.
- Kết quả mong đợi là `Running: True Configured: True Autostart: True`. Mở lại ứng dụng, chọn Codex trên máy này, gửi một tin rồi chạy lại lệnh status. Dòng cuối cho biết thời gian, dịch vụ và mã HTTP gần nhất trên toàn proxy. HTTP 200 chỉ xác nhận dịch vụ đã nhận yêu cầu.
- Trong chế độ Auto, khi ChatGPT trả HTTP 429 với `usage_limit_reached`, proxy thử lại yêu cầu đó qua AI Cheap. Mỗi chat có thời gian chờ riêng. Proxy thử ChatGPT ở yêu cầu kế tiếp sau thời gian chờ, tối đa 5 phút, mặc định 60 giây nếu không có thời điểm đặt lại. Không kiểm tra khi bạn không gửi tin.
- Lỗi mạng, 401, 429 do gửi quá nhanh, yêu cầu nén lịch sử và yêu cầu thiếu mã phiên hợp lệ không kích hoạt chuyển đổi. Nếu chỉ có `previous_response_id`, proxy trả 409 vì AI Cheap không thể đọc lịch sử phía ChatGPT. Model, công cụ và giới hạn ngữ cảnh có thể khác nhau. Kết nối HTTP có thể chậm hơn khi Codex thử WebSocket trước.
- Đây là tích hợp thử nghiệm, phụ thuộc vào giao thức Codex và định dạng lỗi của dịch vụ. Chạy `python3.14 -m unittest discover -s tests -v` hoặc `py -3.14 -m unittest discover -s tests -v` để kiểm tra bằng dữ liệu giả.

## Gỡ, cập nhật và khôi phục

Thoát hẳn Codex, chạy lệnh phù hợp trong thư mục repo rồi mở lại app.

```powershell
py -3.14 setup-router.py uninstall
```

```sh
python3.14 setup-router.py uninstall
```

Lệnh gỡ bỏ cấu hình proxy do trình cài quản lý và tự khởi động, giữ tệp khóa, bản sao lưu và trạng thái. Để cập nhật, gỡ bằng phiên bản cũ, lấy repo mới rồi cài lại.

- Nếu cổng 49381 đang bận hoặc máy đã có proxy khác, không cài chồng. Trình cài từ chối thay thế `openai_base_url` có sẵn. Nếu đã dùng chế độ AI Cheap mặc định, sao lưu config.toml và bỏ dòng cấp cao nhất `model_provider = "aicheap"` trước khi cài, giữ nguyên bảng nhà cung cấp.
- Nếu proxy dừng, thoát Codex trước khi sửa. Đăng xuất rồi đăng nhập lại máy hoặc gỡ và cài lại. Nếu cần khôi phục thủ công, bỏ dòng `openai_base_url = "http://127.0.0.1:49381/v1"` trong config.toml rồi mở lại app. Đối chiếu với `config.toml.backup-router-*` trước khi khôi phục toàn bộ để tránh mất chỉnh sửa mới.
- Các máy đã có bản proxy thủ công riêng cần tiếp tục dùng bản đó hoặc gỡ cấu hình cũ trước. Lệnh uninstall ở đây chỉ quản lý bản trong `~/.codex/aicheap-router`.
