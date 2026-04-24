%% baselines.m
% Compute baseline achievable rates for comparison:
%   1. OMA (TDMA): each user allocated 1/K fraction of time/bandwidth.
%      Rate_OMA_k = (1/K) * log2(1 + P_k * ||h_k||^2)
%   2. NOMA (no rate-splitting): ordered SIC at BS.
%      User 1 decoded last (strongest), user K first (weakest).
%   3. SDMA (no rate-splitting, treat interference as noise):
%      SINR_k = P_k * ||h_k||^2 / (sum_{j!=k} P_j * |h_k' h_j|^2 / ||h_k||^2 + 1)
%
% Inputs:
%   H_SU   : Nt x K_su
%   h_PU   : Nt x 1
%   P_SU   : 1 x K_su
%   P_PU   : scalar
%   R_PU_req: scalar (only needed for CR constraint)
%   RD     : rate-distortion struct
%   QoE    : MOS mapping struct
%
% Outputs:
%   oma_mmf, noma_mmf, sdma_mmf  : Max-Min QoE for each baseline

function [oma_mmf, noma_mmf, sdma_mmf, oma_qoe, noma_qoe, sdma_qoe] = ...
         baselines(H_SU, h_PU, P_SU, P_PU, R_PU_req, RD, QoE)

    [~, K_su] = size(H_SU);

    %% OMA (TDMA): each SU gets 1/K fraction, PU always protected
    R_oma = zeros(1, K_su);
    for k = 1:K_su
        % OMA: SU-k transmits alone for 1/(K_su) fraction
        % No CR concern since SUs transmit in separate slots
        R_oma(k) = (1/K_su) * log2(1 + P_SU(k) * norm(H_SU(:, k))^2);
    end
    psnr_oma = psnr_from_rate(R_oma, RD);
    oma_qoe  = psnr_to_mos(psnr_oma, QoE);
    oma_mmf  = min(oma_qoe);

    %% NOMA (Full SIC): decode in order of channel strength (weakest first)
    % Channel gains
    gains = arrayfun(@(k) norm(H_SU(:,k))^2 * P_SU(k), 1:K_su);
    [~, order] = sort(gains, 'descend');  % strongest last

    R_noma = zeros(1, K_su);
    % Decode order: weakest first -> strongest last
    for idx = 1:K_su
        k = order(idx);
        h_k = H_SU(:, k);
        g_k = h_k / norm(h_k);

        signal = P_SU(k) * norm(h_k)^2;

        % Interference: SUs not yet decoded (indices after in order) + PU
        interf = P_PU * abs(g_k' * h_PU)^2;
        for j_idx = idx+1:K_su
            j = order(j_idx);
            interf = interf + P_SU(j) * abs(g_k' * H_SU(:, j))^2;
        end

        % Apply CR constraint on PU: enforce alpha=1 (no stream splitting)
        % i.e., check PU rate is protected; if not, scale down SU power
        epsilon_PU = 2^R_PU_req - 1;
        tau = max(P_PU * norm(h_PU)^2 / epsilon_PU - 1, 0);
        % NOMA: no stream split, so SU stream acts as interference on PU
        % after decoding all SUs, PU is decoded; residual interference from
        % undecoded SUs at PU decode step.
        % Simplified: use the sum rate computed normally.

        SINR_k = signal / (interf + 1);
        R_noma(k) = log2(1 + SINR_k);
    end
    psnr_noma = psnr_from_rate(R_noma, RD);
    noma_qoe  = psnr_to_mos(psnr_noma, QoE);
    noma_mmf  = min(noma_qoe);

    %% SDMA (treat interference as noise)
    R_sdma = zeros(1, K_su);
    for k = 1:K_su
        h_k = H_SU(:, k);
        g_k = h_k / norm(h_k);

        signal = P_SU(k) * norm(h_k)^2;
        interf = P_PU * abs(g_k' * h_PU)^2;
        for j = 1:K_su
            if j ~= k
                interf = interf + P_SU(j) * abs(g_k' * H_SU(:, j))^2;
            end
        end

        SINR_k = signal / (interf + 1);
        R_sdma(k) = log2(1 + SINR_k);
    end
    psnr_sdma = psnr_from_rate(R_sdma, RD);
    sdma_qoe  = psnr_to_mos(psnr_sdma, QoE);
    sdma_mmf  = min(sdma_qoe);
end
