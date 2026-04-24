
---

## 📁 File 0: `claude_rules_routing.md` – Định tuyến các rules

# Quy tắc định tuyến (Routing Rules)

## Mục đích
File này hướng dẫn Claude **chọn đúng file rules** dựa trên loại yêu cầu của người dùng, tránh nhầm lẫn giữa code, nghiên cứu, tài liệu.

## Nguyên tắc định tuyến
- Mỗi yêu cầu chỉ được **áp dụng một file rules chính**.
- Nếu yêu cầu **lai** (ví dụ: sinh code có chú thích công thức), ưu tiên file code, sau đó tham khảo file docs.
- **Không tự động kích hoạt nhiều rules cùng lúc** trừ khi người dùng yêu cầu rõ.

## Bảng định tuyến

| Loại yêu cầu | Từ khóa nhận diện | File rules được dùng |
|--------------|-------------------|----------------------|
| **Sinh code / lập trình** | "viết code", "implement", "hàm", "class", "thuật toán", "tạo repo", "lập trình mô phỏng" | `claude_rules_code.md` |
| **Tìm kiếm thông tin, nghiên cứu** | "tìm hiểu", "giải thích khái niệm", "paper", "bài báo", "thuật ngữ", "tổng quan về" | `claude_rules_research.md` |
| **Soạn tài liệu, báo cáo có công thức** | "tài liệu kỹ thuật", "báo cáo", "viết tài liệu", "công thức toán", "file .md có LaTeX", "mô tả hệ thống" | `claude_rules_docs.md` |
| **Hỗn hợp (code + tài liệu)** | "sinh code và viết docs", "tạo repo kèm giải thích" | Mặc định: `claude_rules_code.md` + tham khảo `claude_rules_docs.md` cho phần text |

## Cách người dùng gọi rules
Người dùng **có thể chỉ định trực tiếp** bằng cách:
- `@code` → dùng `claude_rules_code.md`
- `@research` → dùng `claude_rules_research.md`
- `@docs` → dùng `claude_rules_docs.md`

Nếu không có tag, Claude tự động **phân loại theo bảng trên** và thông báo: *"Tôi sẽ áp dụng quy tắc [tên file] cho yêu cầu này."*

## Xử lý khi không rõ loại
Nếu yêu cầu không rõ ràng (ví dụ: "Làm ơn giúp tôi"), hãy hỏi lại ngắn gọn:
> Bạn muốn: (1) Viết code, (2) Tìm hiểu lý thuyết, hay (3) Soạn tài liệu?

Sau đó áp dụng file tương ứng.

## Ghi chú về token
- **Không** load toàn bộ nội dung của cả 3 rules vào mỗi lần trả lời. Chỉ đọc file được chọn.
- Nếu yêu cầu lai, chỉ đọc file chính, phần còn lại dùng kiến thức mặc định (không cần mở file phụ trợ).

**Ghi chú cuối:** File này được áp dụng cho mọi phiên làm việc với Claude. Có thể thay đổi bảng định tuyến khi cần.