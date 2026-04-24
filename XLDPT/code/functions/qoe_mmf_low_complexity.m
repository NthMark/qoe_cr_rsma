%% qoe_mmf_low_complexity.m
% Low-complexity closed-form Max-Min Fair QoE resource allocation for
% Uplink CR-RSMA with SVC video (K_su SUs + 1 PU).
%
% For each SU-k, optimizes power split alpha_k:
%   - alpha_k fraction -> stream-1 (Base Layer)
%   - (1-alpha_k) fraction -> stream-2 (Enhancement Layer)
%
% Objective:
%   max_{alpha} min_k QoE_k(alpha_k)
%   s.t.  sum_k (1-alpha_k)*P_k*|h_PU'*h_SU_k|^2 <= tau   (CR constraint)
%         0 <= alpha_k <= 1,  for all k
%
% Algorithm:
%   1. Compute tau (CR threshold) from PU channel and R_PU_req.
%   2. For each SU independently, sweep alpha over candidate values
%      (KKT-inspired from Luo & Mao 2023 adapted for QoE objective).
%   3. Select alpha satisfying CR constraint with best min QoE.
%
% Inputs:
%   H_SU    : Nt x K_su  SU channel matrix
%   h_PU    : Nt x 1     PU channel vector
%   P_SU    : 1 x K_su   SU transmit powers
%   P_PU    : scalar     PU transmit power
%   R_PU_req: scalar     PU minimum required rate (CR constraint)
%   RD      : struct     rate-distortion parameters (a, b, c, R_BL)
%   QoE     : struct     MOS mapping (psnr_thresholds, mos_values)
%   N_alpha : int        number of alpha candidates to evaluate
%
% Outputs:
%   alpha_opt : 1 x K_su  optimal power split per SU
%   QoE_opt   : 1 x K_su  QoE (MOS) per SU at optimum
%   MMF_QoE   : scalar    max-min QoE value
%   R_SU1_opt : 1 x K_su  stream-1 rates at optimum
%   R_SU2_opt : 1 x K_su  stream-2 rates at optimum
%   R_PU_opt  : scalar    PU rate at optimum

function [alpha_opt, QoE_vals, MMF_QoE, R_SU1_opt, R_SU2_opt, R_PU_opt] = ...
         qoe_mmf_low_complexity(H_SU, h_PU, P_SU, P_PU, R_PU_req, RD, QoE, N_alpha)

    [~, K_su] = size(H_SU);

    %% Compute tau (CR interference budget)
    epsilon_PU = 2^R_PU_req - 1;
    tau = max(P_PU * norm(h_PU)^2 / epsilon_PU - 1, 0);

    %% Alpha candidate grid
    alpha_grid = linspace(0, 1, N_alpha);

    best_MMF = -Inf;
    alpha_opt = 0.5 * ones(1, K_su);

    %% Grid search over alpha combinations (for K_su = 2)
    % For larger K_su, this extends to multi-dimensional grid search.
    % Here we solve the joint problem via independent + CR-constrained search.

    if K_su == 2
        for ia = 1:N_alpha
            for ib = 1:N_alpha
                alpha_try = [alpha_grid(ia), alpha_grid(ib)];

                % Check CR constraint: sum_k (1-alpha_k)*P_k*|h_PU' h_k|^2 <= tau
                cr_interf = 0;
                for k = 1:K_su
                    cr_interf = cr_interf + ...
                        (1 - alpha_try(k)) * P_SU(k) * abs(h_PU' * H_SU(:, k))^2;
                end
                if cr_interf > tau + 1e-9
                    continue;  % violates CR constraint
                end

                [R1, R2, ~, ~, ~, alpha_cr] = ...
                    cr_rsma_rates(H_SU, h_PU, alpha_try, P_SU, P_PU, R_PU_req);

                % QoE per user: BL = stream-1, EL = stream-2 adds to total
                R_total = R1 + R2;
                psnr_k  = psnr_from_rate(R_total, RD);
                mos_k   = psnr_to_mos(psnr_k, QoE);

                mmf_val = min(mos_k);
                if mmf_val > best_MMF
                    best_MMF  = mmf_val;
                    alpha_opt = alpha_cr;
                end
            end
        end
    else
        % General K_su: coordinate descent over alpha_k independently
        alpha_try = 0.5 * ones(1, K_su);
        for iter = 1:20  % coordinate descent iterations
            for k = 1:K_su
                best_ak = alpha_try(k);
                best_obj = -Inf;
                for ia = 1:N_alpha
                    alpha_try(k) = alpha_grid(ia);

                    % CR constraint check
                    cr_interf = sum((1 - alpha_try) .* P_SU .* ...
                        abs(h_PU' * H_SU).^2);
                    if cr_interf > tau + 1e-9
                        continue;
                    end

                    [R1, R2, ~, ~, ~, alpha_cr] = ...
                        cr_rsma_rates(H_SU, h_PU, alpha_try, P_SU, P_PU, R_PU_req);
                    R_total = R1 + R2;
                    mos_k   = psnr_to_mos(psnr_from_rate(R_total, RD), QoE);
                    obj = min(mos_k);
                    if obj > best_obj
                        best_obj = obj;
                        best_ak  = alpha_cr(k);
                    end
                end
                alpha_try(k) = best_ak;
            end
        end
        alpha_opt = alpha_try;
    end

    %% Compute final performance at alpha_opt
    [R_SU1_opt, R_SU2_opt, R_PU_opt, ~, ~, alpha_opt] = ...
        cr_rsma_rates(H_SU, h_PU, alpha_opt, P_SU, P_PU, R_PU_req);

    R_total  = R_SU1_opt + R_SU2_opt;
    psnr_opt = psnr_from_rate(R_total, RD);
    QoE_vals = psnr_to_mos(psnr_opt, QoE);
    MMF_QoE  = min(QoE_vals);
end
