%% psnr_to_mos.m
% Map PSNR (dB) to MOS score using piece-wise linear mapping.
%
% Based on Zinner et al. 2010:
%   PSNR > 45.0  -> MOS = 5
%   33.0..44.9   -> MOS = 4
%   27.4..32.9   -> MOS = 3
%   18.7..27.3   -> MOS = 2
%   0..18.6      -> MOS = 1
%   PSNR = 0     -> MOS = 0  (base layer not decoded)
%
% Inputs:
%   psnr : PSNR value(s) in dB
%   QoE  : struct with fields psnr_thresholds and mos_values
%
% Outputs:
%   mos  : MOS score (0..5)

function mos = psnr_to_mos(psnr, QoE)
    mos = zeros(size(psnr));
    for i = 1:numel(psnr)
        if psnr(i) <= 0
            mos(i) = 0;
        else
            % Find which MOS bin
            idx = find(psnr(i) <= QoE.psnr_thresholds, 1, 'first');
            if isempty(idx)
                mos(i) = QoE.mos_values(end);
            else
                mos(i) = QoE.mos_values(idx);
            end
        end
    end
end
