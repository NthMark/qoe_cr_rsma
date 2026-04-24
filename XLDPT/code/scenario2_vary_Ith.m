%% scenario2_vary_Ith.m
% Scenario 2: Reduce CR interference threshold (increase R_PU_req) and observe
% QoE on time axis / vs R_PU_req sweep.
% Corresponds to scenario described in NguyenThienHao's report:
%   "Vary I_th and observe QoE over time"
%
% Here: sweep R_PU_req (PU minimum rate requirement) from 0.1 to 2.0 bps/Hz.
% Fix SNR = 20 dB, K_su = 2.
% For each R_PU_req: compute average Max-Min QoE for CR-RSMA and baselines.

initialize;

snrdB_fixed   = 20;
Pt_fixed      = db2pow(snrdB_fixed);
K_su_s2       = 2;
N_t_s2        = 2;
N_channel_s2  = 200;
Pt_PU_s2      = 1.0;
N_alpha_s2    = 50;
tolerance_s2  = 1e-3;
max_iter_s2   = 100;

RD_s2.a   = 48; RD_s2.b = 30; RD_s2.c = 2.5; RD_s2.R_BL = 0.5;
QoE_s2.psnr_thresholds = [18.6, 27.3, 32.9, 44.9, Inf];
QoE_s2.mos_values      = [1, 2, 3, 4, 5];

R_PU_req_range = 0.1:0.1:2.0;
n_rpq = length(R_PU_req_range);

mmf_rsma_s2  = zeros(1, n_rpq);
mmf_oma_s2   = zeros(1, n_rpq);
mmf_noma_s2  = zeros(1, n_rpq);
pu_rate_s2   = zeros(1, n_rpq);

sigma_SU_s2 = ones(1, K_su_s2);
P_SU_s2     = (Pt_fixed / K_su_s2) * ones(1, K_su_s2);

[H_all, h_PU_all] = channel_generate(N_t_s2, K_su_s2, N_channel_s2, sigma_SU_s2, Pt_PU_s2);

for ir = 1:n_rpq
    R_req = R_PU_req_range(ir);
    fprintf('R_PU_req = %.1f ... ', R_req);

    acc_rsma = 0; acc_oma = 0; acc_noma = 0; acc_pu = 0;

    for n = 1:N_channel_s2
        H_SU = H_all(:, :, n);
        h_PU = h_PU_all(:, :, n);

        [~, ~, mmf_r, ~, ~, R_PU_r] = qoe_mmf_low_complexity(H_SU, h_PU, P_SU_s2, ...
            Pt_PU_s2, R_req, RD_s2, QoE_s2, N_alpha_s2);

        [mmf_o, mmf_no, ~, ~, ~, ~] = baselines(H_SU, h_PU, P_SU_s2, Pt_PU_s2, R_req, RD_s2, QoE_s2);

        acc_rsma = acc_rsma + mmf_r;
        acc_oma  = acc_oma  + mmf_o;
        acc_noma = acc_noma + mmf_no;
        acc_pu   = acc_pu   + R_PU_r;
    end

    mmf_rsma_s2(ir) = acc_rsma / N_channel_s2;
    mmf_oma_s2(ir)  = acc_oma  / N_channel_s2;
    mmf_noma_s2(ir) = acc_noma / N_channel_s2;
    pu_rate_s2(ir)  = acc_pu   / N_channel_s2;
    fprintf('MMF = %.2f\n', mmf_rsma_s2(ir));
end

%% Plot
figure(11); clf;
subplot(2, 1, 1);
plot(R_PU_req_range, mmf_rsma_s2, '-o', 'LineWidth', 1.8, 'MarkerSize', 6, 'DisplayName', 'CR-RSMA');
hold on;
plot(R_PU_req_range, mmf_oma_s2,  '--^', 'LineWidth', 1.8, 'MarkerSize', 6, 'DisplayName', 'OMA');
plot(R_PU_req_range, mmf_noma_s2, '--d', 'LineWidth', 1.8, 'MarkerSize', 6, 'DisplayName', 'NOMA');
hold off;
grid on;
xlabel('R_{PU,req} (bps/Hz)', 'FontSize', 12);
ylabel('Max-Min QoE (MOS)', 'FontSize', 12);
title('Scenario 2: QoE vs CR Threshold (SNR=20dB)', 'FontSize', 12);
legend('Location', 'northeast', 'FontSize', 11);
ylim([0 5.5]);

subplot(2, 1, 2);
plot(R_PU_req_range, pu_rate_s2, '-s', 'LineWidth', 1.8, 'MarkerSize', 6, 'Color', 'r');
hold on;
plot(R_PU_req_range, R_PU_req_range, 'k--', 'LineWidth', 1.2, 'DisplayName', 'R_{PU,req}');
hold off;
grid on;
xlabel('R_{PU,req} (bps/Hz)', 'FontSize', 12);
ylabel('Average PU Rate (bps/Hz)', 'FontSize', 12);
title('Primary User Rate vs CR Threshold', 'FontSize', 12);
legend({'CR-RSMA achieved', 'PU requirement'}, 'Location', 'northwest', 'FontSize', 11);

results_dir = fullfile(fileparts(mfilename('fullpath')), 'results');
saveas(gcf, fullfile(results_dir, 'Scenario2_QoE_vs_Ith.fig'));
saveas(gcf, fullfile(results_dir, 'Scenario2_QoE_vs_Ith.png'));
fprintf('Scenario 2 done.\n');
