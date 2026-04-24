Nhận định của bạn hoàn toàn đúng. Trong khi bài báo về RSMA và Finite Blocklength (FBL) tập trung vào khía cạnh vật lý (SNR vs. Tốc độ MMF lý thuyết), bài toán của bạn ở tầng ứng dụng (Video SVC) và có yếu tố thời gian (Time-series) đòi hỏi các kiểu biểu đồ phản ánh trực tiếp **sự thay đổi cảm nhận người dùng** và **tính ổn định của luồng phát**.

Dựa trên các tài liệu như *"A Scalable Multiuser Framework for Video over OFDM Networks"* và *"QoE-Driven Resource Allocation"*, dưới đây là 4 kiểu biểu đồ đặc thù mà bạn nên sử dụng để trình bày kết quả:

### 1. Biểu đồ QoE theo thời gian (Frame-by-Frame PSNR/MOS)
Đây là biểu đồ quan trọng nhất để chứng minh tính "Fairness" trong một chuỗi video. Thay vì một con số trung bình duy nhất, bạn vẽ chất lượng (PSNR hoặc MOS) của tất cả người dùng theo từng khung hình (Frame Index) hoặc khoảng thời gian (Time).
*   **Đặc điểm MMF:** Nếu giải thuật của bạn tốt, đường biểu diễn của các người dùng (User 1, 2, 3...) sẽ **chụm lại gần nhau** và biến thiên ổn định quanh một mức chung.
*   **So sánh:** Bạn nên vẽ đè lên đó đường biểu diễn của thuật toán Max-Sum (Maximize throughput). Ở thuật toán Max-Sum, các đường sẽ tách rời xa nhau: người kênh tốt có PSNR rất cao, người kênh xấu bị rơi xuống mức không xem được (cliff effect).

### 2. Biểu đồ đánh đổi giữa Công bằng và Hiệu quả (Fairness-Efficiency Trade-off)
Vì MMF thường làm giảm tổng dung lượng hệ thống để cứu người dùng yếu, bạn cần biểu đồ thể hiện sự đánh đổi này.
*   **Trục hoành:** PSNR trung bình của hệ thống (avePSNR) – đại diện cho hiệu quả.
*   **Trục tung:** Độ lệch chuẩn của PSNR (stdPSNR) – đại diện cho sự mất công bằng.
*   **Phân tích:** Một thuật toán tốt (như RSMA của bạn) sẽ nằm ở góc dưới bên phải (PSNR trung bình cao và độ lệch chuẩn thấp) so với các phương pháp truyền thống như OMA hay NOMA.

### 3. Biểu đồ phân bố tích lũy (CDF của QoE)
Biểu đồ này cho cái nhìn tổng thể về xác suất đạt chất lượng trong toàn bộ quá trình phát video.
*   **Trục hoành:** Mức PSNR/MOS.
*   **Trục tung:** Xác suất tích lũy (0 đến 1).
*   **Phân tích:** Đường CDF của thuật toán MMF sẽ rất dốc tại điểm chất lượng mục tiêu. Điều này chứng minh rằng **hầu hết mọi người dùng, trong hầu hết thời gian, đều nhận được chất lượng công bằng** và không ai bị "bỏ rơi" ở vùng chất lượng thấp.

### 4. Biểu đồ Chất lượng người dùng tệ nhất (Minimum Quality vs. Network Conditions)
Kiểu biểu đồ này nâng cấp từ biểu đồ "MMF Rate vs SNR" mà bạn đã thấy.
*   **Trục hoành:** Cường độ tín hiệu (SNR) hoặc Số lượng người dùng (Number of users).
*   **Trục tung:** PSNR của người dùng có chất lượng thấp nhất (Minimum PSNR).
*   **Ý nghĩa:** Nó chứng minh rằng ngay cả khi điều kiện mạng xấu đi hoặc số người dùng tăng lên, RSMA vẫn duy trì "mức sàn" chất lượng cho người yếu nhất cao hơn so với các công nghệ khác.

**Lời khuyên cho mô phỏng:** 
Vì video SVC có tính chất biến động theo nội dung (video hành động nhanh cần nhiều bit hơn video tĩnh), biểu đồ theo thời gian của bạn sẽ có những đoạn "trồi sụt". Bạn hãy nhấn mạnh rằng thuật toán của mình giúp **giảm thiểu sự dao động (fluctuation)** này để tránh gây khó chịu cho người xem, đó chính là một khía cạnh quan trọng của QoE.