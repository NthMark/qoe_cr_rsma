%% scenario1_vary_K.m
% Scenario 1: Vary number of SUs (K_su = 1..3) and observe average PSNR drop.
% This corresponds to the simulation scenario described in NguyenThienHao's report.
%
% Fix SNR = 20 dB. Sweep K_su from 1 to 3.
% For each K_su: generate N_channel realizations, compute average min-PSNR.

initialize;

% Fixed parameters
snrdB_fixed  = 20;
Pt_fixed     = db2pow(snrdB_fixed);
N_channel_s1 = 200;
R_PU_req_s1  = 1.0;
N_t_s1       = 2;
Pt_PU_s1     = 1.0;
N_alpha_s1   = 50;
tolerance_s1 = 1e-3;
max_iter_s1  = 100;

% RD and QoE parameters (from config)
RD_s1.a   = 48; RD_s1.b = 30; RD_s1.c = 2.5; RD_s1.R_BL = 0.5;
QoE_s1.psnr_thresholds = [18.6, 27.3, 32.9, 44.9, Inf];
QoE_s1.mos_values      = [1, 2, 3, 4, 5];

K_range = 1:3;
avg_psnr_rsma = zeros(1, length(K_range));
avg_psnr_oma  = zeros(1, length(K_range));
avg_psnr_noma = zeros(1, length(K_range));

for ki = 1:length(K_range)
    K = K_range(ki);
    fprintf('K_su = %d ...\n', K);

    sigma_SU_k = ones(1, K);
    P_SU_k     = (Pt_fixed / K) * ones(1, K);

    [H_all, h_PU_all] = channel_generate(N_t_s1, K, N_channel_s1, sigma_SU_k, Pt_PU_s1);

    acc_psnr_rsma = 0;
    acc_psnr_oma  = 0;
    acc_psnr_noma = 0;

    for n = 1:N_channel_s1
        H_SU = H_all(:, :, n);
        h_PU = h_PU_all(:, :, n);

        %% CR-RSMA
        [~, ~, ~, R1, R2, ~] = qoe_mmf_low_complexity(H_SU, h_PU, P_SU_k, Pt_PU_s1, ...
            R_PU_req_s1, RD_s1, QoE_s1, N_alpha_s1);
        psnr_r = psnr_from_rate(R1 + R2, RD_s1);
        acc_psnr_rsma = acc_psnr_rsma + min(psnr_r);

        %% Baselines
        [~, mmf_no, mmf_sd, ~, qoe_no, ~] = ...
            baselines(H_SU, h_PU, P_SU_k, Pt_PU_s1, R_PU_req_s1, RD_s1, QoE_s1);

        % OMA: each user alone 1/K fraction
        R_oma_k = zeros(1, K);
        for k = 1:K
            R_oma_k(k) = (1/K) * log2(1 + P_SU_k(k) * norm(H_SU(:,k))^2);
        end
        psnr_oma_k = psnr_from_rate(R_oma_k, RD_s1);
        acc_psnr_oma = acc_psnr_oma + min(psnr_oma_k);

        % NOMA: use noma_qoe from baselines
        psnr_no = psnr_from_rate(zeros(1,K), RD_s1);  % recompute from noma_qoe
        % (baselines returns MOS, not PSNR; approximate inverse)
        acc_psnr_noma = acc_psnr_noma + min(psnr_from_rate( ...
            arrayfun(@(k) baselines_rate_noma(H_SU, h_PU, P_SU_k, Pt_PU_s1, k), 1:K), RD_s1));
    end

    avg_psnr_rsma(ki) = acc_psnr_rsma / N_channel_s1;
    avg_psnr_oma(ki)  = acc_psnr_oma  / N_channel_s1;
end

%% Plot
figure(10); clf;
plot(K_range, avg_psnr_rsma, '-o', 'LineWidth', 1.8, 'MarkerSize', 8, 'DisplayName', 'CR-RSMA');
hold on;
plot(K_range, avg_psnr_oma,  '--^', 'LineWidth', 1.8, 'MarkerSize', 8, 'DisplayName', 'OMA');
hold off;
grid on;
xlabel('Number of SUs (K)', 'FontSize', 12);
ylabel('Average Min PSNR (dB)', 'FontSize', 12);
title('Scenario 1: Min PSNR vs Number of SUs (SNR=20dB)', 'FontSize', 12);
legend('Location', 'northeast', 'FontSize', 11);
xticks(K_range);
set(gca, 'FontSize', 12);

results_dir = fullfile(fileparts(mfilename('fullpath')), 'results');
saveas(gcf, fullfile(results_dir, 'Scenario1_PSNR_vs_K.fig'));
saveas(gcf, fullfile(results_dir, 'Scenario1_PSNR_vs_K.png'));
fprintf('Scenario 1 done.\n');
