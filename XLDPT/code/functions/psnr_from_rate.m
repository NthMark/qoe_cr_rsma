%% psnr_from_rate.m
% Compute PSNR from achievable rate using a rate-distortion model.
%
% Model: PSNR(R) = a - b * exp(-c * R)  [dB]
% where R is in bits/s/Hz.
%
% If R < R_BL (base layer not decoded), PSNR = 0 (video undecodable).
%
% Inputs:
%   R    : achievable rate (scalar or array)
%   RD   : struct with fields a, b, c, R_BL
%
% Outputs:
%   psnr : PSNR value(s) in dB (0 if base layer not decoded)

function psnr = psnr_from_rate(R, RD)
    psnr = zeros(size(R));
    idx = R >= RD.R_BL;
    psnr(idx) = RD.a - RD.b .* exp(-RD.c .* R(idx));
    % psnr(~idx) = 0  (BL not received)
end
