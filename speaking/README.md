# MS TRANG SPEAKING SKILL

Web tĩnh luyện IELTS Speaking, mục tiêu 7.5: shadowing 5 bước, 28 bài mẫu, từ vựng theo chủ đề, luyện đề forecast, thi thử và ôn từ ngắt quãng.

## Dùng

Mở trang bằng Chrome hoặc Edge trên máy tính để nhận giọng nói. Tiến độ lưu trong trình duyệt, sao lưu ở trang **Cài đặt**.

Mọi tính năng chạy được không cần khóa. Muốn Claude chấm kỹ hơn và viết bài mẫu theo ý riêng, nhập khóa Claude API của bạn ở **Cài đặt**. Khóa nằm trong trình duyệt của bạn, không nằm trong mã nguồn. **Không commit khóa vào repo này.**

## Chạy trên máy

```
python3 -m http.server 8000
```

Mở `http://localhost:8000`.

## Tệp

- `index.html`: toàn bộ giao diện và nội dung
- `site.js`: kết nối Claude API
- `forecast.json`: chủ đề forecast cập nhật hằng ngày, kèm nguồn. Chỉ lấy tên chủ đề từ các nguồn, câu hỏi được viết lại
- `update_forecast.py`: chạy mỗi ngày bằng GitHub Actions, không dùng AI
- `check_forecast.py`: kiểm tra `forecast.json` trước khi đẩy lên
- `vendor/`: PDF.js (Apache 2.0) và Mammoth (BSD 2-Clause), dùng để đọc đề PDF và Word
