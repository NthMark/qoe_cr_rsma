%% jain_fairness.m
% Compute Jain's Fairness Index for a vector of QoE values.
%
%   J = (sum_k QoE_k)^2 / (K * sum_k QoE_k^2)
%
% Input:  qoe : 1 x K vector of QoE (MOS) values
% Output: J   : Jain fairness index in [1/K, 1]

function J = jain_fairness(qoe)
    K = numel(qoe);
    J = sum(qoe)^2 / (K * sum(qoe.^2) + eps);
end
