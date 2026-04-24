# CLAUDE.md — Project Rules & Workflow

> File này định nghĩa các quy tắc làm việc với repo và quy trình quản lý docs.  
> Claude phải đọc file này mỗi khi bắt đầu task liên quan đến docs hoặc code update.

---

## 1. Cấu trúc Project

```
A+dpt/
├── CLAUDE.md               ← file này (quy tắc + workflow)
├── main.py                 ← entry point mô phỏng
├── requirements.txt
├── src/
│   ├── config.py           ← tham số hệ thống (source of truth cho numbers)
│   ├── channel.py          ← mô hình kênh Rayleigh + path loss
│   ├── svc.py              ← SVC layers → PSNR/MOS lookup
│   ├── rsma.py             ← rate computations (RSMA / NOMA / OMA)
│   ├── solvers.py          ← bisection + LP (HiGHS)
│   ├── metrics.py          ← min-QoE, Jain's, outage
│   └── simulate.py         ← Monte-Carlo sweep
├── docs/
│   ├── current_setup.md    ← [AUTHORITATIVE] công thức đang chạy trong code
│   ├── modifying_setup.md  ← yêu cầu thay đổi do người dùng bổ sung
│   ├── plan_setup.md       ← kế hoạch merge (Claude tạo)
│   └── updated_setup.md    ← spec hợp nhất chờ chốt (Claude tạo)
└── results/                ← output PNG + summary.txt
```

---

## 2. Quy trình Docs — 4-File Workflow

### Vai trò từng file

| File | Ai tạo/sở hữu | Mô tả |
|---|---|---|
| `current_setup.md` | Claude (reflect code) | Phản ánh **chính xác** công thức đang được code. Không có "gợi ý", không có "thay đổi từ X sang Y". |
| `modifying_setup.md` | Người dùng | Các thay đổi mong muốn: công thức mới, yêu cầu mới, context học thuật. Không cần khớp code. |
| `plan_setup.md` | Claude (generate) | Bảng diff + quyết định merge + gợi ý bổ sung từ Claude. Có thể có bảng so sánh, pros/cons. |
| `updated_setup.md` | Claude (generate) | Spec hợp nhất cuối cùng — **chỉ định nghĩa công thức**, không ghi "thay đổi từ gì". Khi người dùng chốt → code được cập nhật theo. |

### Luồng thực thi

```
[Người dùng] viết modifying_setup.md
        │
        ▼
[Claude] đọc current_setup + modifying_setup
        │
        ▼
[Claude] tạo plan_setup.md
  - Bảng diff: current vs modifying
  - Quyết định từng thành phần (adopt / keep / merge)
  - Gợi ý bổ sung
        │
        ▼
[Người dùng] review plan_setup, có thể yêu cầu chỉnh
        │
        ▼
[Claude] tạo updated_setup.md (từ plan đã được duyệt)
        │
        ▼
[Người dùng] chốt updated_setup
        │
        ▼
[Claude] cập nhật code src/ theo updated_setup
[Claude] overwrite current_setup.md ← updated_setup.md
[Claude] chạy main.py --quick để verify
```

### Quy tắc bất biến

1. **`current_setup.md` luôn phản ánh code** — không được để lệch.
2. **`updated_setup.md` không ghi diff** — chỉ ghi công thức/setup cuối cùng.
3. **`plan_setup.md` là nơi duy nhất ghi diff** — "thay X bằng Y" chỉ xuất hiện ở đây.
4. Sau khi chốt và update code, **reset vòng lặp**: `modifying_setup.md` được lưu giữ như lịch sử, Claude tạo `modifying_setup_v2.md` nếu có yêu cầu mới tiếp theo.

---

## 3. Quy tắc viết docs

- **current_setup / updated_setup**: chỉ dùng công thức LaTeX, bảng, code reference — không có prose giải thích "tại sao thay đổi".
- **plan_setup**: có thể dùng prose, pros/cons, bảng so sánh.
- Mỗi công thức trong docs phải có chú thích `→ file:function` để truy ngược code.
- Không thêm section "Future Work" vào `updated_setup` — để vào `plan_setup`.

---

## 4. Quy tắc code

- **Không thay đổi code** khi chưa có file `updated_setup.md` được người dùng chốt.
- Khi cập nhật code theo `updated_setup`:
  1. Cập nhật `config.py` trước (source of truth cho numbers).
  2. Cập nhật `rsma.py` / `solvers.py` theo thứ tự bottom-up.
  3. Chạy `python main.py --quick` để verify không có lỗi runtime.
  4. Overwrite `current_setup.md` ← `updated_setup.md`.
- Không xoá baseline (OMA, NOMA, Equal-Power) khi refactor.
- Không thêm feature chưa có trong `updated_setup`.

---

## 5. Tham số quan trọng (source: current_setup.md)

Các giá trị đang chạy trong code — đọc từ `src/config.py`:

| Tham số | Giá trị hiện tại |
|---|---|
| K (tổng users) | 3 |
| PSNR_svc | (0.0, 30.0, 35.0, 40.0) dB |
| MOS_svc | (1.0, 2.5, 3.8, 4.5) |
| R_svc | (0.4, 1.0, 2.0) bps/Hz |
| P_max | 20 dBm |
| I_th | −70 dBm |
| N0 | −90 dBm |
| n_realizations | 400 |

> Khi `updated_setup.md` được chốt, bảng này sẽ được cập nhật.
