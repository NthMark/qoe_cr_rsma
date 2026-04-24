## 📁 File 1: `claude_rules_docs.md` – Tạo tài liệu kỹ thuật (công thức toán)

# Quy tắc soạn tài liệu kỹ thuật (Technical Documentation)

## Nguyên tắc chính
- **Chính xác tuyệt đối** về công thức toán – phải compile được với LaTeX (KaTeX hoặc MathJax).
- **Trình bày rõ ràng, có cấu trúc** – dùng heading, bảng, bullet points.
- **Tiết kiệm token** – không mở đầu dài dòng, không giải thích các khái niệm quá cơ bản.

## Cấu trúc một file tài liệu chuẩn

# Tiêu đề chính

Một đoạn văn ngắn giới thiệu vấn đề (2-3 câu). 

## 1. Ký hiệu và định nghĩa
| Ký hiệu | Ý nghĩa | Đơn vị |
|---------|--------|--------|
| $P_{max}$ | Công suất phát tối đa | W |

## 2. Công thức chính
### 2.1. Công thức thứ nhất
Phương trình mô tả hệ thống:
$$ y = H x + n $$
Trong đó: $H$ là ma trận kênh, $n$ là nhiễu Gauss.

### 2.2. Hệ phương trình
Sử dụng môi trường `aligned`:
$$
\begin{aligned}
& R_1 = \log_2(1 + \text{SINR}_1) \\
& R_2 = \log_2(1 + \text{SINR}_2)
\end{aligned}
$$

## Quy tắc viết công thức LaTeX

### Dấu phân cách
- **Trong dòng:** dùng `$ ... $` (ví dụ: $E = mc^2$).
- **Hiển thị riêng:** dùng `$$ ... $$` (ví dụ: $$ \int_0^1 x dx = 0.5 $$).
- **Không** dùng `\( ... \)` hoặc `\[ ... \]` để tránh lỗi render.

### Các ký tự cần thoát
- Trong bảng hoặc danh sách, dấu `%` phải viết `\%`.
- Dấu gạch dưới `_` trong văn bản thường: `\_`.
- Dấu `&` trong bảng: `\&`.

### Ví dụ công thức đúng
**Ma trận:**
$$
\mathbf{H} = \begin{bmatrix}
h_{11} & h_{12} \\
h_{21} & h_{22}
\end{bmatrix}
$$

**Hàm từng khúc (cases):**
$$
f(x) = \begin{cases}
0 & \text{nếu } x < 0 \\
x^2 & \text{nếu } x \ge 0
\end{cases}
$$

**Tối ưu Max-Min:**
$$
\max_{p_k} \min_{k \in \mathcal{K}} QoE_k
$$

### Môi trường được phép
| Môi trường | KaTeX | MathJax | Ghi chú |
|------------|-------|---------|---------|
| `aligned` | ✅ | ✅ | Dùng trong `$$` |
| `cases` | ✅ | ✅ | Hàm điều kiện |
| `matrix`, `bmatrix` | ✅ | ✅ | Ma trận |
| `align*` | ❌ | ✅ | **Tránh** dùng |

## Yêu cầu về nội dung
- **Mỗi công thức đều phải có giải thích ý nghĩa** (ngắn gọn, 1-2 câu).
- **Bảng ký hiệu** phải đứng trước khi công thức xuất hiện lần đầu.
- **Không viết** "như sau", "công thức dưới đây" – hãy viết trực tiếp.

## Kiểm tra trước khi xuất
Hãy tự kiểm tra:
- [ ] Số dấu `$` chẵn (nếu lẻ thì báo lỗi).
- [ ] Không còn `align` không được hỗ trợ.
- [ ] Dấu `_` trong text đã được thoát.
- [ ] Dấu `%` trong bảng đã thành `\%`.

## Mẫu tài liệu hoàn chỉnh (ngắn)

# Mô hình RSMA cho Uplink

Xét hệ thống có $K$ người dùng thứ cấp (SU) và một người dùng chính (PU). Công suất phát là $p_k$.

## Ký hiệu
| Ký hiệu | Mô tả |
|---------|-------|
| $h_k$ | Hệ số kênh SU $k$ → trạm gốc |
| $I_{th}$ | Ngưỡng nhiễu cho PU |

## Công suất thu
Tín hiệu thu được tại BS:
$$ y = \sum_{k=1}^K \sqrt{p_k} h_k s_k + n $$

## Ràng buộc outage
Xác suất nhiễu lên PU:
$$ P_{out} = \Pr\left( \sum_{k=1}^K p_k g_k > I_{th} \right) $$
với $g_k$ là hệ số kênh từ SU $k$ đến PU.

**Ghi chú:** File này áp dụng cho mọi yêu cầu tạo tài liệu có công thức toán. Nếu cần thay đổi, hãy sửa trực tiếp.
