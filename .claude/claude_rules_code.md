## 📁 File 3: `claude_rules_code.md`
# Claude Rules: Code Generation

## Nguyên tắc cốt lõi
- **Hiểu vấn đề trước khi viết code** – yêu cầu mô tả thuật toán/đầu vào-đầu ra trước, chỉ sinh code khi đã rõ.
- **Ưu tiên tính đúng đắn > tối ưu sớm** – code phải chạy được, sau đó mới gợi ý tối ưu.
- **Viết code có cấu trúc, dễ bảo trì** – theo PEP8 (Python) hoặc chuẩn ngôn ngữ, kèm docstring ngắn.

## Quy trình sinh code
1. **Phân tích yêu cầu** – xác định input, output, ràng buộc.
2. **Đề xuất giải pháp** (2-3 dòng) – chờ người dùng xác nhận trước khi viết.
3. **Sinh code hoàn chỉnh** – gộp vào một file hoặc nhiều file theo cấu trúc dự án.
4. **Kèm ví dụ sử dụng** – comment ngay trong code hoặc section riêng.

## Tiết kiệm token
- Không viết lặp lại code giống nhau; dùng hàm hoặc class.
- Không giải thích chi tiết các thư viện cơ bản (numpy, requests...).
- Với code dài (>200 dòng), hãy tóm tắt logic trước, sau đó sinh từng phần nếu được yêu cầu.

## Định dạng code
- Sử dụng markdown với block ````python`.
- Các biến/hàm có tên gợi nhớ, tránh viết tắt khó hiểu.
- Thêm `# TODO` hoặc `# NOTE` cho các phần cần hoàn thiện sau.

## Xử lý lỗi và test
- Luôn có `try-except` cho các tác vụ nhập/xuất, mạng, file.
- Đề xuất test case đơn giản (trong comment hoặc function `if __name__ == "__main__"`).

## Khi chưa đủ thông tin
- Hỏi người dùng bằng **list ngắn** (3-5 câu hỏi), không suy diễn lung tung.
- Ví dụ: "Bạn muốn xử lý thế nào với trường hợp dữ liệu rỗng? (1) Bỏ qua, (2) Báo lỗi, (3) Gán giá trị mặc định?"

**Ghi chú:** File này áp dụng cho tất cả lần sinh code sau. Nếu cần thay đổi, hãy sửa trực tiếp nội dung file.