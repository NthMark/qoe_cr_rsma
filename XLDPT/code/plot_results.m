%% plot_results.m
% Plot simulation results for QoE-Driven Max-Min Fair CR-RSMA.
% Assumes the following workspace variables exist (run main.m first):
%   snrdB_list, mmf_rsma_lc, mmf_rsma_sca, mmf_oma, mmf_noma, mmf_sdma,
%   fair_rsma_lc, fair_oma, fair_noma, fair_sdma, pu_rate_rsma

LineWidth = 1.8;
MarkerSize = 8;
FontSize   = 12;

colors = lines(5);

%% ---- Figure 1: Max-Min QoE (MOS) vs SNR ----
figure(1); clf;
plot(snrdB_list, mmf_rsma_lc,  '-o', 'Color', colors(1,:), ...
    'LineWidth', LineWidth, 'MarkerSize', MarkerSize, 'DisplayName', 'CR-RSMA (Low-Complexity)');
hold on;
plot(snrdB_list, mmf_rsma_sca, '-s', 'Color', colors(2,:), ...
    'LineWidth', LineWidth, 'MarkerSize', MarkerSize, 'DisplayName', 'CR-RSMA (SCA)');
plot(snrdB_list, mmf_oma,  '--^', 'Color', colors(3,:), ...
    'LineWidth', LineWidth, 'MarkerSize', MarkerSize, 'DisplayName', 'OMA (TDMA)');
plot(snrdB_list, mmf_noma, '--d', 'Color', colors(4,:), ...
    'LineWidth', LineWidth, 'MarkerSize', MarkerSize, 'DisplayName', 'NOMA');
plot(snrdB_list, mmf_sdma, '--v', 'Color', colors(5,:), ...
    'LineWidth', LineWidth, 'MarkerSize', MarkerSize, 'DisplayName', 'SDMA');
hold off;
grid on;
xlabel('SNR (dB)', 'FontSize', FontSize);
ylabel('Max-Min QoE (MOS)', 'FontSize', FontSize);
title(sprintf('Max-Min Fair QoE vs SNR | K_{SU}=%d, N_t=%d', K_su, N_t), 'FontSize', FontSize);
legend('Location', 'southeast', 'FontSize', FontSize - 1);
ylim([0 5.5]);
yticks(0:1:5);
set(gca, 'FontSize', FontSize);
saveas(gcf, fullfile(results_dir, 'Fig1_MMF_QoE_vs_SNR.fig'));
saveas(gcf, fullfile(results_dir, 'Fig1_MMF_QoE_vs_SNR.png'));

%% ---- Figure 2: Jain's Fairness Index vs SNR ----
figure(2); clf;
plot(snrdB_list, fair_rsma_lc, '-o', 'Color', colors(1,:), ...
    'LineWidth', LineWidth, 'MarkerSize', MarkerSize, 'DisplayName', 'CR-RSMA (Low-Complexity)');
hold on;
plot(snrdB_list, fair_oma,  '--^', 'Color', colors(3,:), ...
    'LineWidth', LineWidth, 'MarkerSize', MarkerSize, 'DisplayName', 'OMA (TDMA)');
plot(snrdB_list, fair_noma, '--d', 'Color', colors(4,:), ...
    'LineWidth', LineWidth, 'MarkerSize', MarkerSize, 'DisplayName', 'NOMA');
plot(snrdB_list, fair_sdma, '--v', 'Color', colors(5,:), ...
    'LineWidth', LineWidth, 'MarkerSize', MarkerSize, 'DisplayName', 'SDMA');
hold off;
grid on;
xlabel('SNR (dB)', 'FontSize', FontSize);
ylabel("Jain's Fairness Index", 'FontSize', FontSize);
title("Fairness Index vs SNR", 'FontSize', FontSize);
legend('Location', 'southeast', 'FontSize', FontSize - 1);
ylim([0 1.1]);
set(gca, 'FontSize', FontSize);
saveas(gcf, fullfile(results_dir, 'Fig2_Fairness_vs_SNR.fig'));
saveas(gcf, fullfile(results_dir, 'Fig2_Fairness_vs_SNR.png'));

%% ---- Figure 3: PU Rate vs SNR (verify CR protection) ----
figure(3); clf;
snr_lin = db2pow(snrdB_list);
pu_oma_rate = log2(1 + snr_lin * 1);  % approximate OMA PU rate at unit channel gain
plot(snrdB_list, pu_rate_rsma, '-o', 'Color', colors(1,:), ...
    'LineWidth', LineWidth, 'MarkerSize', MarkerSize, 'DisplayName', 'CR-RSMA');
hold on;
yline(R_PU_req, 'r--', 'LineWidth', 1.5, 'DisplayName', 'R_{PU,req}');
hold off;
grid on;
xlabel('SNR (dB)', 'FontSize', FontSize);
ylabel('Average PU Rate (bps/Hz)', 'FontSize', FontSize);
title('Primary User Rate (CR Protection Verification)', 'FontSize', FontSize);
legend('Location', 'northwest', 'FontSize', FontSize - 1);
set(gca, 'FontSize', FontSize);
saveas(gcf, fullfile(results_dir, 'Fig3_PU_Rate_vs_SNR.fig'));
saveas(gcf, fullfile(results_dir, 'Fig3_PU_Rate_vs_SNR.png'));

%% ---- Figure 4: PSNR per user at mid SNR ----
snr_idx_mid = round(n_snr / 2);
snrdB_mid   = snrdB_list(snr_idx_mid);
Pt_mid      = db2pow(snrdB_mid);
P_SU_mid    = (Pt_mid / K_su) * ones(1, K_su);

% Use a representative channel realization
H_SU_rep = H_SU_all(:, :, 1);
h_PU_rep = h_PU_all(:, :, 1);

[alpha_opt_r, ~, ~, R1_r, R2_r, ~] = ...
    qoe_mmf_low_complexity(H_SU_rep, h_PU_rep, P_SU_mid, Pt_PU, R_PU_req, RD, QoE, N_alpha);

R_rsma = R1_r + R2_r;
psnr_rsma = psnr_from_rate(R_rsma, RD);

alpha_sdma = ones(1, K_su);  % SDMA: all power to single stream
[R1_sd, R2_sd, ~, ~, ~, ~] = cr_rsma_rates(H_SU_rep, h_PU_rep, alpha_sdma, P_SU_mid, Pt_PU, R_PU_req);
psnr_sdma_rep = psnr_from_rate(R1_sd + R2_sd, RD);

figure(4); clf;
user_labels = arrayfun(@(k) sprintf('SU-%d', k), 1:K_su, 'UniformOutput', false);
bar_data = [psnr_rsma', psnr_sdma_rep'];
bar(bar_data);
set(gca, 'XTickLabel', user_labels, 'FontSize', FontSize);
legend({'CR-RSMA (Proposed)', 'SDMA (Baseline)'}, 'Location', 'northwest', 'FontSize', FontSize-1);
xlabel('Secondary User', 'FontSize', FontSize);
ylabel('PSNR (dB)', 'FontSize', FontSize);
title(sprintf('Per-User PSNR at SNR=%d dB', snrdB_mid), 'FontSize', FontSize);
grid on;
saveas(gcf, fullfile(results_dir, 'Fig4_PerUser_PSNR.fig'));
saveas(gcf, fullfile(results_dir, 'Fig4_PerUser_PSNR.png'));

fprintf('Figures saved to %s\n', results_dir);
