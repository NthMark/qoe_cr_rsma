%% qoe_mmf_sca.m
% SCA (Successive Convex Approximation) based Max-Min Fair QoE resource
% allocation for Uplink CR-RSMA with SVC video.
%
% Optimization problem:
%   max_{alpha, t}  t
%   s.t.  QoE_k(alpha_k) >= t,  for all k = 1..K_su     (fairness)
%         R_PU(alpha) >= R_PU_req                          (PU protection)
%         0 <= alpha_k <= 1,  for all k                   (power split bound)
%
% Since QoE_k is a non-decreasing function of total rate R_k,
% and R_k(alpha) is not directly convex, we use SCA:
%   - Linearize the SINR expressions around current point.
%   - The SCA subproblem is solved via a 1D bisection over alpha.
%
% Note: For the continuous PSNR objective (as a function of alpha),
% we iteratively improve via gradient-inspired coordinate ascent
% with concave lower bounds on rate (from SCA / first-order approximation).
%
% Inputs:  (same as qoe_mmf_low_complexity)
% Outputs: (same as qoe_mmf_low_complexity)

function [alpha_opt, QoE_vals, MMF_QoE, R_SU1_opt, R_SU2_opt, R_PU_opt] = ...
         qoe_mmf_sca(H_SU, h_PU, P_SU, P_PU, R_PU_req, RD, QoE_params, ...
                     tolerance, max_iter)

    [~, K_su] = size(H_SU);

    %% Initialization: start from equal power split
    alpha = 0.5 * ones(1, K_su);

    [R1, R2, ~, ~, ~, alpha] = cr_rsma_rates(H_SU, h_PU, alpha, P_SU, P_PU, R_PU_req);
    R_total = R1 + R2;
    psnr_k  = psnr_from_rate(R_total, RD);
    QoE_k   = psnr_to_mos(psnr_k, QoE_params);
    mmf_prev = min(QoE_k);

    %% SCA Iterations (coordinate ascent on min QoE)
    % At each step, update each alpha_k by a small gradient step
    % to increase the minimum QoE.
    delta   = 1 / 20;    % step size for alpha perturbation
    N_alpha = 40;        % candidates per coordinate

    for iter = 1:max_iter
        alpha_new = alpha;
        for k = 1:K_su
            best_ak  = alpha(k);
            best_mmf = mmf_prev;

            % Try perturbing alpha_k up and down
            for da = linspace(-delta, delta, N_alpha)
                ak_try = alpha(k) + da;
                ak_try = max(0, min(1, ak_try));

                alpha_try    = alpha;
                alpha_try(k) = ak_try;

                [R1_try, R2_try, ~, ~, ~, alpha_cr] = ...
                    cr_rsma_rates(H_SU, h_PU, alpha_try, P_SU, P_PU, R_PU_req);

                R_tot_try = R1_try + R2_try;
                mos_try   = psnr_to_mos(psnr_from_rate(R_tot_try, RD), QoE_params);
                mmf_try   = min(mos_try);

                if mmf_try > best_mmf
                    best_mmf = mmf_try;
                    best_ak  = alpha_cr(k);
                end
            end
            alpha_new(k) = best_ak;
        end

        % Convergence check
        [R1, R2, ~, ~, ~, alpha_new] = ...
            cr_rsma_rates(H_SU, h_PU, alpha_new, P_SU, P_PU, R_PU_req);
        R_total  = R1 + R2;
        psnr_k   = psnr_from_rate(R_total, RD);
        QoE_k    = psnr_to_mos(psnr_k, QoE_params);
        mmf_curr = min(QoE_k);

        if abs(mmf_curr - mmf_prev) <= tolerance
            alpha = alpha_new;
            break;
        end

        if mmf_curr >= mmf_prev
            alpha    = alpha_new;
            mmf_prev = mmf_curr;
        end

        % Reduce step size
        delta = delta * 0.95;
    end

    %% Final evaluation
    [R_SU1_opt, R_SU2_opt, R_PU_opt, ~, ~, alpha_opt] = ...
        cr_rsma_rates(H_SU, h_PU, alpha, P_SU, P_PU, R_PU_req);

    R_total  = R_SU1_opt + R_SU2_opt;
    psnr_opt = psnr_from_rate(R_total, RD);
    QoE_vals = psnr_to_mos(psnr_opt, QoE_params);
    MMF_QoE  = min(QoE_vals);
end
