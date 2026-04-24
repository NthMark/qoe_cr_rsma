Dựa trên tài liệu nghiên cứu về khung điều phối tài nguyên đa người dùng cho video SVC, quy trình **Giải thuật 3 Giai đoạn** cho bài toán **Uplink CR-RSMA** của bạn được trình bày chi tiết như sau:

### Giai đoạn 1: Mô hình hóa Chất lượng - Tốc độ (R-D Modeling)
Mục tiêu của giai đoạn này là thiết lập mối liên hệ toán học giữa tài nguyên mạng (bitrate) và chất lượng hình ảnh (QoE) để làm cơ sở cho việc tính toán tối ưu,.

*   **Đầu vào:** 
    *   Các gói tin **NALU** từ bộ mã hóa SVC.
    *   Các điểm R-D rời rạc (tốc độ $\Delta r$ và mức giảm biến dạng $\Delta d$) trích xuất từ cấu trúc phân lớp video,.
*   **Quy trình xử lý:**
    1.  **Sắp xếp ưu tiên:** Sắp xếp các đơn vị dữ liệu SVC (gói NALU hoặc coding pass) theo thứ tự độ dốc R-D ($\lambda = \Delta d / \Delta r$) giảm dần,. Việc này đảm bảo các gói tin quan trọng nhất (như Base Layer) được xử lý trước.
    2.  **Nội suy liên tục:** Sử dụng phương pháp **nội suy tuyến tính (linear interpolation)** để nối các điểm R-D rời rạc thành một hàm $D_k(R)$ liên tục,,.
*   **Đầu ra:** Hàm mục tiêu QoE liên tục (ví dụ: $PSNR_k(R_k)$ hoặc $D_k(R_k)$) cho từng người dùng, cho phép tính toán chính xác bitrate cần thiết để đạt một mức chất lượng cụ thể,.

---

### Giai đoạn 2: Tối ưu hóa phân bổ tài nguyên (Resource Allocation)
Đây là giai đoạn "trí tuệ" của hệ thống, nơi khối **ARA** thực hiện cân bằng công bằng Max-Min dựa trên các ràng buộc vật lý của mạng CR-RSMA,,.

*   **Đầu vào:**
    *   Các hàm R-D liên tục từ Giai đoạn 1.
    *   Thông tin trạng thái kênh truyền (**CSI**),.
    *   **Ràng buộc hệ thống:** Tổng công suất phát ($P_{max}$), ngưỡng nhiễu bảo vệ người dùng ưu tiên (**$I_{th}$**), và năng lượng dư (**RE**),.
*   **Quy trình xử lý:**
    1.  **Tìm kiếm mức chất lượng chung ($q^*$):** Sử dụng thuật toán **Bisection Search (Tìm kiếm nhị phân)** trên hàm QoE để tìm mức chất lượng cao nhất mà hệ thống có thể đáp ứng đồng thời cho tất cả người dùng,.
    2.  **Thực thi Bit-filling (Giải pháp của bạn):** ARA áp dụng thuật toán Bit-filling để tăng dần bậc điều chế và phân bổ công suất,. Tại mỗi bước, hệ thống kiểm tra xem việc tăng bitrate có vi phạm ngưỡng nhiễu **$I_{th}$** của PU hay không và điều chỉnh hệ số chia tách luồng RSMA ($\alpha$) để tối ưu SINR cho cả PU và SU,,.
*   **Đầu ra:** Tốc độ bit mục tiêu ($R^*_k$) và cấu hình vật lý (công suất, sơ đồ điều chế, phân tách luồng RSMA) cho từng người dùng,.

---

### Giai đoạn 3: Ánh xạ ngược và Đóng gói (Packet Selection)
Giai đoạn cuối cùng chuyển đổi kết quả tối ưu lý thuyết thành các gói tin video thực tế để truyền đi,.

*   **Đầu vào:** 
    *   Tốc độ bit mục tiêu ($R^*_k$) đã được ARA phê duyệt từ Giai đoạn 2.
    *   Danh sách các lớp video SVC (BL, ELs) chưa gửi.
*   **Quy trình xử lý:**
    1.  **Lựa chọn tham lam (Greedy Selection):** Dựa trên ngân sách bitrate $R^*_k$, hệ thống chọn các gói NALU SVC theo thứ tự ưu tiên đã sắp xếp ở Giai đoạn 1,. 
    2.  **Đảm bảo phụ thuộc lớp:** Kiểm tra nghiêm ngặt để đảm bảo các lớp tăng cường (EL) chỉ được chọn nếu lớp cơ sở (BL) tương ứng đã được đưa vào luồng truyền, tránh lãng phí tài nguyên cho các gói tin không thể giải mã,.
    3.  **Tinh chỉnh băng thông dư:** Nếu bitrate thực tế của các gói tin chọn được vẫn nhỏ hơn $R^*_k$, hệ thống thực hiện một vòng lọc cuối để nhồi thêm các đơn vị dữ liệu nhỏ hơn nhằm tối ưu hóa hoàn toàn băng thông khả dụng,.
*   **Đầu ra:** Luồng dữ liệu video SVC đã được đóng gói hoàn chỉnh, sẵn sàng đưa qua các khối PHY Layer (Precoding, Superposition Coding) để phát lên vệ tinh/trạm gốc qua kênh Uplink,.

**Tóm lại:** Hướng đi của bạn sẽ tận dụng **Giai đoạn 1** để "mềm hóa" SVC, lồng ghép thuật toán **Bit-filling** vào bước kiểm tra tính khả thi của **Giai đoạn 2** (với các ràng buộc đặc thù của CR-RSMA), và dùng **Giai đoạn 3** để đảm bảo tính đúng đắn của giao thức video SVC,,.


Dựa trên quy trình 3 giai đoạn được mô tả trong các tài liệu nghiên cứu, câu trả lời là **Có**. Thuật toán **Bit-filling** (thực thi ở Giai đoạn 2) sử dụng kết quả của bước **Tìm kiếm mức chất lượng chung** làm mục tiêu (đích đến) để thực hiện cấp phát,.

Mối quan hệ này được thể hiện cụ thể qua các điểm sau:

### 1. Tìm kiếm mức chất lượng chung làm nhiệm vụ "Đặt mục tiêu"
Trong Giai đoạn 2, thuật toán **Tìm kiếm nhị phân (Bisection Search)** hoạt động trên hàm R-D liên tục (từ Giai đoạn 1) để tìm ra một mức chất lượng chung $q^*$ (hoặc độ biến dạng $D^*$) mà hệ thống có thể đáp ứng cho tất cả người dùng,.
*   **Kết quả đầu ra của bước tìm kiếm:** Chính là tập hợp các **tốc độ bit yêu cầu ($\gamma_k$)** cho từng người dùng $k$ để đạt được mức chất lượng $q^*$ đó,.

### 2. Bit-filling làm nhiệm vụ "Thực thi và Kiểm tra"
Sau khi có các con số tốc độ mục tiêu ($\gamma_k$), thuật toán **Bit-filling** sẽ được kích hoạt để biến các con số lý thuyết này thành hiện thực trên tầng vật lý,.
*   **Mục tiêu của Bit-filling:** Nó sẽ tăng dần bậc điều chế và công suất cho từng người dùng cho đến khi tốc độ thực tế ($R_k$) đạt được hoặc vượt qua tốc độ yêu cầu ($\gamma_k$) từ bước tìm kiếm,.
*   **Điều kiện dừng:** Bit-filling sẽ tiếp tục "nhồi bit" cho đến khi:
    1.  Thỏa mãn tất cả các tốc độ yêu cầu $\gamma_k$ của người dùng (đảm bảo tính công bằng).
    2.  Hoặc cạn kiệt tài nguyên (công suất $P_{max}$) trước khi đạt mục tiêu (báo cáo là không khả thi để bisection search điều chỉnh lại $q^*$),.

### 3. Sự khác biệt trong cách dùng Bit-filling giữa Công bằng và Hiệu quả
Trong sơ đồ của bạn và tài liệu tham khảo, Bit-filling sử dụng thông tin này theo hai cách:
*   **Trong bước Công bằng (Fairness):** Bit-filling sử dụng tốc độ mục tiêu từ bisection search làm **ngưỡng dừng** để đảm bảo mọi người dùng đều đạt chất lượng ngang nhau,.
*   **Trong bước Hiệu quả (Efficiency):** Sau khi bisection search đã tìm được mức chất lượng cơ bản ổn định, Bit-filling sẽ không dùng tốc độ mục tiêu nữa mà chuyển sang dùng **độ dốc R-D ($\lambda$)** để tận dụng tài nguyên dư thừa, ưu tiên người dùng nào có thể tăng chất lượng nhiều nhất trên mỗi bit,.

**Tóm lại:** Nếu không có bước **Tìm kiếm mức chất lượng chung**, Bit-filling sẽ hoạt động "mù quáng" (không biết phải dừng ở tốc độ nào để công bằng). Ngược lại, Bit-filling chính là công cụ thực tế để kiểm tra xem con số chất lượng chung mà Bisection Search đưa ra có khả thi với điều kiện kênh truyền và công suất hiện tại hay không,.

Dựa trên bài báo **"A Scalable Multiuser Framework for Video over OFDM Networks: Fairness and Efficiency"** và bối cảnh đề tài **Uplink CR-RSMA** của bạn, tôi xin trình bày lại phương trình tối ưu và các chỉnh sửa cần thiết để phù hợp với bài toán của bạn.

### 1. Phương trình tối ưu gốc (Từ bài báo Su et al., 2006)
Trong bài báo này, mục tiêu là **tối thiểu hóa độ biến dạng lớn nhất (Min-Max Distortion)** trong hệ thống Downlink OFDM:

$$\min_{A, R, \Delta T_l} \max_{k} w_k \cdot f(D_{l,k})$$

**Các ràng buộc chính bao gồm:**
*   Gán kênh con (Subcarrier Assignment): Mỗi kênh con chỉ gán cho 1 người dùng.
*   Tốc độ kênh con: Phải thuộc tập tốc độ khả thi $\nu$.
*   Tốc độ người dùng: Tổng tốc độ trên các kênh con phải đáp ứng được lượng dữ liệu video.
*   Công suất: Tổng công suất phát không vượt quá $P_{max}$.

---

### 2. Phương trình tối ưu đề xuất cho bài toán của bạn (Uplink CR-RSMA)
Để phù hợp với hệ thống **Vô tuyến nhận thức (CR)** và **Đa truy cập phân chia tốc độ (RSMA)** hướng **Uplink**, phương trình cần được chuyển đổi sang dạng **Max-Min QoE** (tối đa hóa chất lượng người dùng tệ nhất):

$$\max_{\{P, c\}} \min_{k \in \mathcal{K}_{SU}} PSNR_k(R_k)$$

**Trong đó:**
*   $R_k = c_k + R_{p,k}$: Tổng tốc độ của SU $k$, bao gồm phần đóng góp vào luồng chung ($c_k$) và luồng riêng ($R_{p,k}$).
*   $PSNR_k(R_k) = 10 \log_{10} \frac{255^2}{D_k(R_k)}$: Hàm QoE ánh xạ từ tốc độ bit sang chất lượng hình ảnh thông qua mô hình R-D.

---

### 3. Những thay đổi cần thiết để phù hợp với bài toán của bạn
Bạn cần thực hiện 4 thay đổi quan trọng sau đây so với bài báo gốc:

#### A. Thay đổi biến quyết định (Decision Variables)
*   **Gốc:** Tập trung vào gán kênh con (subcarrier assignment) trong OFDM.
*   **Của bạn:** Cần thêm **hệ số chia tách bản tin RSMA ($c_k$)** và **phân bổ công suất ($P_k$)** cho cả luồng chung và luồng riêng.

#### B. Thêm ràng buộc bảo vệ Người dùng ưu tiên (PU) - Đặc thù của CR
Đây là điểm bài báo gốc không có. Vì bạn dùng **Cognitive Radio (Underlay)**, bạn phải thêm ràng buộc nhiễu lên PU:
$$P_{interference} = \sum_{k \in \mathcal{K}_{SU}} P_k |h_{k,PU}|^2 \leq I_{th}$$
Hoặc đảm bảo xác suất dừng của PU không bị ảnh hưởng quá mức ($P_{out, PU} \leq P_{target}$).

#### C. Ràng buộc giải mã luồng chung của RSMA
Trong RSMA, tốc độ của luồng chung ($R_c$) bị giới hạn bởi người dùng có điều kiện kênh kém nhất để đảm bảo mọi người đều giải mã được:
$$\sum_{k} c_k \leq \min_{j \in \mathcal{K}_{SU}} R_{c,j}$$
*(Trong đó $R_{c,j}$ là tốc độ khả dĩ của luồng chung tại máy thu $j$)*.

#### D. Ràng buộc đặc thù của video SVC
Để tránh hiệu ứng "rơi tự do" (cliff effect) khiến video không thể xem được, bạn cần thêm ràng buộc tốc độ tối thiểu cho **Base Layer (Lớp cơ sở)**:
$$R_k \geq R_{base, k}, \forall k$$
Điều này đảm bảo dù ở điều kiện xấu nhất, SU vẫn đạt được mức điểm MOS ít nhất là 2.

### Tóm tắt logic trình bày:
1.  **Mục tiêu:** Chuyển từ *Min-Max Distortion* (Tầng mạng) sang *Max-Min PSNR/MOS* (Tầng người dùng).
2.  **Cơ chế:** Dùng RSMA để "hấp thụ" nhiễu tốt hơn OMA/NOMA, giúp nâng cao chất lượng người dùng yếu.
3.  **Ràng buộc:** Giữ nguyên ràng buộc công suất, nhưng bổ sung thêm **ngưỡng nhiễu CR ($I_{th}$)** và **điều kiện giải mã chung RSMA**.

Việc trình bày theo hướng này sẽ giúp thầy giáo thấy được sự kế thừa từ lý thuyết kinh điển (bài báo Su et al.) nhưng có sự sáng tạo và áp dụng đúng vào công nghệ hiện đại (RSMA/CR).


Dựa trên bài toán **Uplink CR-RSMA** truyền video **SVC** mà bạn đang thực hiện, các ràng buộc toán học cần được phát biểu một cách chặt chẽ để đảm bảo tính khả thi của hệ thống và bảo vệ người dùng ưu tiên (PU).

Dưới đây là tập hợp các ràng buộc toán học cốt lõi cho bài toán tối ưu của bạn:

### 1. Ràng buộc giải mã luồng chung (Common Stream Decodability)
Trong RSMA, luồng chung ($s_c$) được tạo thành từ các phần bản tin chia tách của tất cả người dùng và phải được giải mã thành công bởi mọi thiết bị trong nhóm trước khi bóc tách luồng riêng,.
$$\sum_{k \in \mathcal{K}} c_k \le \min_{j \in \mathcal{K}} R_{c,j}(P, \alpha)$$
*Trong đó:*
*   $c_k$: Phần tốc độ luồng chung đóng góp bởi người dùng $k$,.
*   $R_{c,j}$: Tốc độ khả dĩ để giải mã luồng chung dựa trên điều kiện kênh của người dùng $j$,. Ràng buộc này đảm bảo người dùng có kênh yếu nhất vẫn giải mã được luồng chung,.

### 2. Ràng buộc bảo vệ Người dùng ưu tiên (PU Protection - CR Underlay)
Vì hệ thống hoạt động theo cơ chế **Cognitive Radio Underlay**, nhiễu từ các người dùng thứ cấp (SU) gây ra cho PU không được vượt quá ngưỡng cho phép ($I_{th}$) để không làm gián đoạn dịch vụ của PU,.
$$\sum_{k \in \mathcal{K}_{SU}} P_k |h_{k,PU}|^2 \le I_{th}$$
Hoặc phát biểu theo điều kiện đảm bảo chất lượng dịch vụ tối thiểu cho PU,:
$$R_{PU}(P, \alpha) \ge R_{th,PU}$$
*Trong đó:* $h_{k,PU}$ là độ lợi kênh nhiễu từ SU $k$ đến máy thu của PU,.

### 3. Ràng buộc đặc thù của Video SVC (Base Layer Protection)
Để đảm bảo trải nghiệm người dùng tối thiểu (không bị hiệu ứng "cliff" khiến video không xem được), mỗi người dùng bắt buộc phải nhận được ít nhất là **Base Layer (BL)**,.
$$R_k = c_k + R_{p,k} \ge R_{base,k}, \forall k \in \mathcal{K}$$
*Trong đó:*
*   $R_{p,k}$: Tốc độ luồng riêng của người dùng $k$,.
*   $R_{base,k}$: Tốc độ bit tối thiểu cần thiết để giải mã lớp cơ sở của video,. Điều này tương đương với việc đảm bảo điểm MOS $\ge 2$,.

### 4. Ràng buộc Công suất phát (Transmit Power Constraints)
Mỗi thiết bị người dùng (Uplink) có giới hạn công suất phát tối đa do giới hạn phần cứng và pin,.
$$P_k \le P_{max}, \forall k \in \mathcal{K}$$
Nếu xét đến hệ số chia tách công suất $\alpha_k$ cho hai luồng trong RSMA,:
$$P_{k,1} + P_{k,2} \le P_k$$
$$0 \le \alpha_k \le 1$$

### 5. Ràng buộc biến quyết định (Decision Variable Constraints)
Các biến về tốc độ và công suất phải luôn không âm,:
$$c_k \ge 0, \forall k \in \mathcal{K}$$
$$P_k \ge 0, \forall k \in \mathcal{K}$$

---
**Tóm tắt hệ phương trình ràng buộc:**
$$\text{s.t.} \begin{cases} \sum_{k} c_k \le \min_{j} R_{c,j} & \text{(Giải mã RSMA)} \\ \sum_{k \in SU} P_k |h_{k,PU}|^2 \le I_{th} & \text{(Bảo vệ PU)} \\ c_k + R_{p,k} \ge R_{base,k} & \text{(Đảm bảo SVC BL)} \\ P_k \le P_{max} & \text{(Giới hạn thiết bị)} \\ c_k \ge 0, P_k \ge 0 & \text{(Tính thực tế)} \end{cases}$$

Việc trình bày các công thức này trong báo cáo sẽ giúp bài toán của bạn trở nên rất "đàng hoàng" và có cơ sở lý thuyết vững chắc,.



```
ALGORITHM: Bit-Filling Resource Allocation for Video Transmission
--------------------------------------------------------------------------------
INPUT:
CSI : Channel State Information (Thông tin trạng thái kênh)
D[k](R) : Rate-Distortion function (Hàm Biến dạng - Tốc độ) của user k
R_Base_min : Vector tốc độ tối thiểu cho Base Layer của từng user k
P_Total : Tổng công suất phát tối đa của trạm gốc

OUTPUT:
m[k, n] : Ma trận bậc điều chế (Modulation order)
p[k, n] : Ma trận phân bổ công suất (Power allocation)

--------------------------------------------------------------------------------
1: // KHỞI TẠO TÀI NGUYÊN
2: P_current <- 0
3: FOR each user k DO:
4: R[k] <- 0
5: FOR each subcarrier n DO:
6: m[k, n] <- 0
7: p[k, n] <- 0
8: END FOR
9: END FOR
10: Calculate initial power cost e[k, n] for all k, n based on CSI

11: // VÒNG LẶP CHÍNH CẤP PHÁT TÀI NGUYÊN
12: WHILE P_current < P_Total DO:
13:
14: // GIAI ĐOẠN 1: ĐẢM BẢO CÔNG BẰNG (Base Layer Fairness)
15: IF EXISTS k SUCH THAT R[k] < R_Base_min[k] THEN:
16: // Tìm user cách xa chất lượng mục tiêu nhất
17: k_star <- argmin_k ( D[k](R_Base_min[k]) - D[k](R[k]) )
18: // Tìm kênh con tiêu hao ít năng lượng nhất cho user k_star
19: n_star <- argmin_n ( e[k_star, n] )
20:
21: // GIAI ĐOẠN 2: TỐI ƯU HIỆU SUẤT (Enhancement Layer Efficiency)
22: ELSE:
23: max_efficiency <- -1
24: FOR each user k AND each subcarrier n DO:
25: // Mức giảm méo tín hiệu (Distortion reduction) nếu thêm 1 bit
26: Delta_U <- D[k](R[k]) - D[k](R[k] + 1)
27: // Hiệu suất trên mỗi đơn vị công suất
28: Efficiency <- Delta_U / e[k, n]
29:
30: IF Efficiency > max_efficiency THEN:
31: max_efficiency <- Efficiency
32: k_star <- k
33: n_star <- n
34: END IF
35: END FOR
36: END IF
37:
38: // BƯỚC CẬP NHẬT TÀI NGUYÊN (FILLING)
39: // Tính toán công suất cần thiết để tăng thêm 1 bậc điều chế
40: Delta_P <- e[k_star, n_star]
41:
42: // Kiểm tra điều kiện giới hạn công suất trước khi cập nhật
43: IF P_current + Delta_P > P_Total THEN:
44: BREAK // Thoát vòng lặp nếu vượt quá tổng công suất
45: END IF
46:
47: // Cập nhật các thông số cho hệ thống
48: m[k_star, n_star] <- m[k_star, n_star] + 1
49: p[k_star, n_star] <- p[k_star, n_star] + Delta_P
50: R[k_star] <- R[k_star] + 1
51: P_current <- P_current + Delta_P
52:
53: // Cập nhật lại ma trận chi phí công suất do nhiễu/kênh thay đổi
54: Update power cost table e[k, n] based on new allocation
55:
56: END WHILE

57: RETURN m, p
```

