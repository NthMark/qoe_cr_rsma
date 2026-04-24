%% config.m
% Configuration parameters for QoE-Driven Max-Min Fair Resource Allocation
% for Scalable Video Streaming in Uplink CR-RSMA Networks
%
% System: K Secondary Users (SU) + 1 Primary User (PU) transmit to BS.
% Each SU uses Rate-Splitting: splits message into stream-1 (low-rate)
% and stream-2 (high-rate). PU does not split (sends single stream).
% BS decodes in order: s1_1, s1_2, ..., s1_{K-1}, s_PU,
%                      then s2_1, ..., s2_{K-1}  (standard UL CR-RSMA).
%
% SVC video: Base Layer (BL) -> common/stream-1 allocation,
%            Enhancement Layer (EL) -> stream-2 allocation.
% QoE (MOS) mapped from PSNR via lookup table.

clear; close all; clc;

%% ---- Network Parameters ----
K_su     = 2;       % Number of secondary users (SUs)
N_t      = 2;       % Number of BS receive antennas (MISO uplink: Nt antennas at BS)

%% ---- Power Parameters ----
snrdB_list = 5:5:30;    % SNR range (dB) for simulation sweep
Pt_PU    = 1.0;          % PU transmit power (normalized, fixed)

%% ---- CR Interference Threshold ----
% PU outage probability must not exceed OMA baseline
R_PU_req = 1.0;          % PU minimum required rate (bits/s/Hz) for QoS
% The constraint is derived from:
%   P_out^CR-RSMA <= P_out^OMA  =>  interference from SU stream-2 <= tau
% tau is computed per channel realization in functions

%% ---- SVC Video Parameters ----
% Rate-distortion model: PSNR(R) = a - b * exp(-c * R)
% Fitted parameters (example, from H.264/SVC literature)
RD.a  = 48;    % PSNR saturation value (dB)
RD.b  = 30;    % PSNR drop at zero rate
RD.c  = 2.5;   % Rate-distortion decay constant
RD.R_BL = 0.5; % Minimum rate needed for Base Layer decode (bits/s/Hz)

%% ---- QoE (MOS) Mapping ----
% Piece-wise linear mapping from PSNR (dB) to MOS [1..5]
% Based on Zinner et al. 2010 Table
QoE.psnr_thresholds = [18.6, 27.3, 32.9, 44.9, Inf];  % upper bounds
QoE.mos_values      = [1,    2,    3,    4,    5  ];

%% ---- Simulation Parameters ----
N_channel = 200;        % Number of Monte Carlo channel realizations
tolerance = 1e-3;       % Convergence tolerance for iterative algorithms
max_iter  = 100;        % Maximum SCA iterations

%% ---- Channel Model ----
% Rayleigh fading: h ~ CN(0, sigma^2 * I_Nt)
% Path loss modeled in sigma
sigma_SU = ones(1, K_su);   % SU channel variance (normalized)
sigma_PU = 1.0;              % PU channel variance

%% ---- Alpha (power-split) search ----
% alpha_k in [0,1]: fraction of SU-k power allocated to stream-1 (BL)
% (1 - alpha_k): fraction allocated to stream-2 (EL)
N_alpha  = 50;   % grid resolution for low-complexity sweep

%% ---- Results Storage Filenames ----
results_dir = fullfile(fileparts(mfilename('fullpath')), 'results');
if ~exist(results_dir, 'dir'), mkdir(results_dir); end
