%% cr_rsma_rates.m
% Compute per-user achievable rates for Uplink CR-RSMA with K SUs and 1 PU.
%
% System model (K=2 SUs, 1 PU):
%   Received signal at BS:
%       y = h_PU * sqrt(P_PU) * s_PU
%         + sum_k ( h_SU_k * (sqrt(alpha_k * P_k) * s_{k,1}
%                             + sqrt((1-alpha_k)*P_k) * s_{k,2}) )
%         + n,    n ~ CN(0, I)
%
%   Decoding order at BS:
%     1. Decode s_{1,1}, ..., s_{K-1,1}  (SU stream-1s, low rate / BL)
%     2. Decode s_PU                     (PU full message)
%     3. Decode s_{1,2}, ..., s_{K-1,2}  (SU stream-2s, high rate / EL)
%     (Last SU, index K, does NOT split -- or can be treated as PU here)
%
%   In our K_su-user model, PU is a separate user not splitting.
%   CR constraint: interference from SU stream-2 on PU <= tau (derived below).
%
% Inputs:
%   H_SU   : Nt x K_su  channel matrix for SUs (columns = users)
%   h_PU   : Nt x 1     PU channel vector
%   alpha  : 1 x K_su   power split fractions for each SU (stream-1 fraction)
%   P_SU   : 1 x K_su   transmit power per SU
%   P_PU   : scalar     PU transmit power
%   R_PU_req: scalar    PU minimum required rate (for CR outage constraint)
%
% Outputs:
%   R_SU1  : 1 x K_su  achievable rate of SU stream-1 (BL rate)
%   R_SU2  : 1 x K_su  achievable rate of SU stream-2 (EL rate)
%   R_PU   : scalar     PU achievable rate
%   R_total: 1 x K_su  total SU rate = R_SU1 + R_SU2
%   tau    : scalar     maximum allowed interference from SU stream-2 to PU
%   alpha_cr: 1 x K_su  alpha satisfying CR constraint (clipped if needed)

function [R_SU1, R_SU2, R_PU, R_total, tau, alpha_cr] = ...
         cr_rsma_rates(H_SU, h_PU, alpha, P_SU, P_PU, R_PU_req)

    [~, K_su] = size(H_SU);

    %% ---- CR interference threshold tau ----
    % PU SINR under OMA (SUs silent):
    %   gamma_PU_OMA = P_PU * |h_PU' * w_PU|^2  (MRC at BS = ||h_PU||^2 * P_PU)
    % PU outage under OMA at rate R_PU_req:
    %   P_out_OMA = Pr(log2(1 + gamma_PU_OMA) < R_PU_req)
    % For deterministic analysis (given channel), use instantaneous constraint:
    %   R_PU^{CR-RSMA} >= R_PU_req  =>  enforce SINR_PU >= 2^R_PU_req - 1
    %
    % Decoding order: BS decodes stream-1s first, then PU.
    % At PU decode step, stream-1s have been cancelled.
    % Residual interference on PU = sum_k (1-alpha_k)*P_k*|h_PU'*h_SU_k|^2 (stream-2)
    %
    % tau: max allowed residual interference (stream-2) on PU channel.
    %   From: P_PU * ||h_PU||^2 / (tau + 1) >= 2^R_PU_req - 1
    %   => tau = P_PU * ||h_PU||^2 / (2^R_PU_req - 1) - 1

    epsilon_PU = 2^R_PU_req - 1;
    tau = P_PU * norm(h_PU)^2 / epsilon_PU - 1;
    tau = max(tau, 0);   % tau must be non-negative

    %% ---- Enforce CR constraint on alpha ----
    % Interference from SU-k stream-2 on PU channel:
    %   I_k = (1 - alpha_k) * P_k * |h_PU' * h_SU_k|^2
    % Total: sum_k I_k <= tau
    %
    % Strategy: clip alpha_k from below so that total interference <= tau.
    % alpha_k_min_k = 1 - tau / (K_su * P_k * |h_PU' * h_SU_k|^2)
    %
    % For simplicity, distribute tau equally among SUs.
    alpha_cr = alpha;
    tau_per_su = tau / K_su;
    for k = 1:K_su
        cross_gain = abs(h_PU' * H_SU(:, k))^2;
        if cross_gain > 0
            alpha_min_k = 1 - tau_per_su / (P_SU(k) * cross_gain);
            alpha_min_k = max(alpha_min_k, 0);
            alpha_cr(k) = max(alpha(k), alpha_min_k);
        end
    end
    alpha_cr = min(alpha_cr, 1);  % alpha in [0,1]

    %% ---- SINR Computation ----
    % Step 1: Decode SU stream-1 sequentially
    % Interference seen when decoding s_{k,1}:
    %   - PU signal: P_PU * |h_SU_k' * h_PU|^2  (cross-channel at user k's direction)
    %     Note: in uplink BS uses MRC per stream. For simplicity use matched filter.
    %   - Other SU stream-1s not yet decoded
    %   - All SU stream-2s (not yet decoded)
    % Approximate: use single-antenna-equivalent SINR (no precoding at BS side).
    %   For Nt-antenna BS with MRC for each stream, effective channel gain = ||h||^2.

    % Precompute signal powers for each SU
    % BS uses matched filter (MRC) direction h_SU_k / ||h_SU_k|| for SU-k.
    h_SU_norm = vecnorm(H_SU);   % 1 x K_su, channel norms

    % Effective signal gain for SU-k stream at BS using MRC:
    %   g_k = ||(h_SU_k/||h_SU_k||)' * H_SU||^2  -- this is just projected
    % For simplicity (single stream MRC), effective SNR for SU-k:
    %   signal = P_k * ||h_SU_k||^2
    %   interference from user j != k (MRC mismatch) = P_j * |h_SU_k' * h_SU_j|^2 / ||h_SU_k||^2

    % -- Decode Stream-1 of SU-k --
    % Interference = PU + all stream-2s + stream-1s of j > k (treat as noise, decode in order)
    % Here we use simultaneous (non-ordered) SINR for simplicity,
    % treating all other streams as noise at decode step for stream-1.

    R_SU1 = zeros(1, K_su);
    R_SU2 = zeros(1, K_su);

    for k = 1:K_su
        h_k = H_SU(:, k);
        g_k = h_k / norm(h_k);   % MRC direction for SU-k

        % Signal power: stream-1 of SU-k
        signal1 = alpha_cr(k) * P_SU(k) * norm(h_k)^2;

        % Interference for stream-1 decode:
        %   - PU signal
        interf1 = P_PU * abs(g_k' * h_PU)^2;
        %   - Stream-2 of all SUs (not cancelled yet)
        for j = 1:K_su
            interf1 = interf1 + (1 - alpha_cr(j)) * P_SU(j) * abs(g_k' * H_SU(:, j))^2;
        end
        %   - Stream-1 of other SUs (treat as noise; alternatively decode in order)
        for j = 1:K_su
            if j ~= k
                interf1 = interf1 + alpha_cr(j) * P_SU(j) * abs(g_k' * H_SU(:, j))^2;
            end
        end
        % Note: for ordered SIC, stream-1 of j < k would be cancelled; 
        % we use the conservative (treat as noise) bound here.

        SINR1_k = signal1 / (interf1 + 1);
        R_SU1(k) = log2(1 + SINR1_k);

        % Signal power: stream-2 of SU-k
        signal2 = (1 - alpha_cr(k)) * P_SU(k) * norm(h_k)^2;

        % Interference for stream-2 decode:
        % After SIC: stream-1s of all SUs and PU have been cancelled.
        %   - Stream-2 of other SUs
        interf2 = 0;
        for j = 1:K_su
            if j ~= k
                interf2 = interf2 + (1 - alpha_cr(j)) * P_SU(j) * abs(g_k' * H_SU(:, j))^2;
            end
        end

        SINR2_k = signal2 / (interf2 + 1);
        R_SU2(k) = log2(1 + SINR2_k);
    end

    % PU rate: after stream-1s are cancelled, PU decoded before stream-2s
    g_PU = h_PU / norm(h_PU);
    signal_PU = P_PU * norm(h_PU)^2;
    interf_PU = 0;
    for k = 1:K_su
        interf_PU = interf_PU + (1 - alpha_cr(k)) * P_SU(k) * abs(g_PU' * H_SU(:, k))^2;
    end
    SINR_PU = signal_PU / (interf_PU + 1);
    R_PU = log2(1 + SINR_PU);

    R_total = R_SU1 + R_SU2;
end
