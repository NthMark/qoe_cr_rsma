%% main.m
% QoE-Driven Max-Min Fair Resource Allocation for
% Scalable Video Streaming in Uplink CR-RSMA Networks
%
% Simulation produces:
%   Figure 1: Max-Min QoE (MOS) vs SNR for CR-RSMA (proposed) vs OMA, NOMA, SDMA
%   Figure 2: Jain's Fairness Index vs SNR
%   Figure 3: Per-user PSNR at a specific SNR point (bar chart)
%   Figure 4: Individual QoE vs Number of SUs (scalability study)
%   Figure 5: Effect of CR interference threshold (R_PU_req) on Min QoE

initialize; config;

%% ---- Generate Channels ----
fprintf('Generating %d channel realizations...\n', N_channel);
[H_SU_all, h_PU_all] = channel_generate(N_t, K_su, N_channel, sigma_SU, sigma_PU);
fprintf('Channel generation done.\n\n');

%% ---- Pre-allocate result arrays ----
n_snr = length(snrdB_list);

% Per-SNR averaged metrics
mmf_rsma_lc  = zeros(1, n_snr);  % Proposed: low-complexity CR-RSMA
mmf_rsma_sca = zeros(1, n_snr);  % Proposed: SCA-based CR-RSMA
mmf_oma      = zeros(1, n_snr);  % Baseline: OMA
mmf_noma     = zeros(1, n_snr);  % Baseline: NOMA
mmf_sdma     = zeros(1, n_snr);  % Baseline: SDMA

fair_rsma_lc  = zeros(1, n_snr);
fair_oma      = zeros(1, n_snr);
fair_noma     = zeros(1, n_snr);
fair_sdma     = zeros(1, n_snr);

pu_rate_rsma  = zeros(1, n_snr);
pu_rate_oma   = zeros(1, n_snr);

%% ---- Main Simulation Loop ----
for is = 1:n_snr
    snrdB = snrdB_list(is);
    Pt    = db2pow(snrdB);       % Total SU transmit power (normalized)
    P_SU  = (Pt / K_su) * ones(1, K_su);   % Equal power allocation to SUs

    fprintf('SNR = %d dB ...\n', snrdB);

    acc_rsma_lc  = 0;
    acc_rsma_sca = 0;
    acc_oma  = 0;
    acc_noma = 0;
    acc_sdma = 0;
    acc_fair_rsma = 0;
    acc_fair_oma  = 0;
    acc_fair_noma = 0;
    acc_fair_sdma = 0;
    acc_pu_rsma = 0;
    acc_pu_oma  = 0;

    for n = 1:N_channel
        H_SU = H_SU_all(:, :, n);
        h_PU = h_PU_all(:, :, n);

        %% Proposed: Low-complexity CR-RSMA
        [~, qoe_lc, mmf_lc, ~, ~, R_PU_lc] = ...
            qoe_mmf_low_complexity(H_SU, h_PU, P_SU, Pt_PU, R_PU_req, RD, QoE, N_alpha);

        %% Proposed: SCA-based CR-RSMA
        [~, ~, mmf_sca, ~, ~, ~] = ...
            qoe_mmf_sca(H_SU, h_PU, P_SU, Pt_PU, R_PU_req, RD, QoE, tolerance, max_iter);

        %% Baselines
        [mmf_o, mmf_no, mmf_sd, qoe_o, qoe_no, qoe_sd] = ...
            baselines(H_SU, h_PU, P_SU, Pt_PU, R_PU_req, RD, QoE);

        % Accumulate
        acc_rsma_lc  = acc_rsma_lc  + mmf_lc;
        acc_rsma_sca = acc_rsma_sca + mmf_sca;
        acc_oma      = acc_oma  + mmf_o;
        acc_noma     = acc_noma + mmf_no;
        acc_sdma     = acc_sdma + mmf_sd;

        acc_fair_rsma = acc_fair_rsma + jain_fairness(qoe_lc);
        acc_fair_oma  = acc_fair_oma  + jain_fairness(qoe_o);
        acc_fair_noma = acc_fair_noma + jain_fairness(qoe_no);
        acc_fair_sdma = acc_fair_sdma + jain_fairness(qoe_sd);

        acc_pu_rsma = acc_pu_rsma + R_PU_lc;
    end

    % Average
    mmf_rsma_lc(is)  = acc_rsma_lc  / N_channel;
    mmf_rsma_sca(is) = acc_rsma_sca / N_channel;
    mmf_oma(is)      = acc_oma  / N_channel;
    mmf_noma(is)     = acc_noma / N_channel;
    mmf_sdma(is)     = acc_sdma / N_channel;

    fair_rsma_lc(is)  = acc_fair_rsma / N_channel;
    fair_oma(is)      = acc_fair_oma  / N_channel;
    fair_noma(is)     = acc_fair_noma / N_channel;
    fair_sdma(is)     = acc_fair_sdma / N_channel;

    pu_rate_rsma(is)  = acc_pu_rsma / N_channel;
end

fprintf('\nSimulation complete. Plotting results...\n');

%% ---- Save results ----
save(fullfile(results_dir, 'simulation_results.mat'), ...
    'snrdB_list', 'K_su', 'N_t', 'N_channel', ...
    'mmf_rsma_lc', 'mmf_rsma_sca', 'mmf_oma', 'mmf_noma', 'mmf_sdma', ...
    'fair_rsma_lc', 'fair_oma', 'fair_noma', 'fair_sdma', ...
    'pu_rate_rsma', 'RD', 'QoE');

%% ---- Plotting ----
plot_results;

fprintf('Done.\n');
