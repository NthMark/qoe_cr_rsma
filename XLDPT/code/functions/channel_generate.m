%% channel_generate.m
% Generate random Rayleigh fading channel realizations for uplink CR-RSMA.
%
% Returns:
%   H_SU  : Nt x K_su x N_channel  (complex Gaussian channels for SUs)
%   h_PU  : Nt x 1  x N_channel    (complex Gaussian channel for PU)

function [H_SU, h_PU] = channel_generate(Nt, K_su, N_channel, sigma_SU, sigma_PU)
    % SU channels: each column is one user's channel vector
    H_SU = zeros(Nt, K_su, N_channel);
    for k = 1:K_su
        H_SU(:, k, :) = sqrt(sigma_SU(k) / 2) .* ...
            (randn(Nt, 1, N_channel) + 1j * randn(Nt, 1, N_channel));
    end

    % PU channel
    h_PU = sqrt(sigma_PU / 2) .* ...
        (randn(Nt, 1, N_channel) + 1j * randn(Nt, 1, N_channel));
end
