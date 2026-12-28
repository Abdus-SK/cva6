# Night log, 28 Dec 2026

## 02:22 start
- run9 was already running (PID 75923, started 01:57:58). Not restarted.
- This machine has no Verilator, RISC-V compiler or test programs. The sim testbench tarball has no tests in it.
  Installing locally under ~/FYP/tools (no sudo), as HANDOFF allows.
- ~02:25 User is installing verilator, riscv64-elf-gcc, llvm etc. with pacman; using those. Stopped my own toolchain download.

## Phase 1a: run9 (trimmed core) finished 02:31  -- MEASURED (Quartus 25.1std, 5CSXFC6D6F31C6)
Command: run9.sh (started before this session's work). map 442 s, fit 1418 s, sta 162 s.
- ALMs 33,553 / 41,910 (80 %)   registers 16,804   RAM blocks 96 / 553 (554,016 bits)   DSP 22 / 112
- Fmax 27.16 MHz (slow 85C), 27.66 MHz (slow 0C). Target 25 MHz met in the report.
  b.sdc asks for 50 MHz, so the slack figures are negative against 20 ns.
- Worst paths: csr_regfile pmpaddr_q[371] -> lsu i_pipe_reg_load d_o[215], 36.19 ns, 37 logic levels (PMP check). Top 5 are all this pair.
- Not verified: bus and interrupts are virtual pins, so I/O timing is not checked; nothing run on the board.

Per-block table (ALMs needed; also fit3/entity.txt):
```
block                                                             ALMs     ALUTs     regs  M10K  DSP
cva6_fit_top                                                   33553.0     49786    16804    96   22
  i_cva6|                                                      33209.9     49785    16804    96   22
    commit_stage_i|                                               78.0       132        0     0    0
    controller_i|                                                  1.6         3        0     0    0
    csr_regfile_i|                                              3079.9      4561     1679     0    2
    ex_stage_i|                                                15545.9     25110     5118     0   16
      alu_wrapper_i|                                            1349.3      2053        0     0    0
      branch_unit_i|                                             121.7       232        0     0    0
      csr_buffer_i|                                                4.2         1       15     0    0
      fpu_gen.fpu_i|                                            8084.9     13298     2540     0    5
      lsu_i|                                                    3773.9      5577     2100     0    2
      i_mult|                                                   1317.2      2348      463     0    9
    i_frontend|                                                 2070.1      3151     1880     4    0
      bht_gen.i_bht|                                             633.8      1083      403     0    0
      btb_gen.i_btb|                                              66.8       139        0     4    0
      i_instr_queue|                                             553.3       703     1038     0    0
      i_instr_realign|                                            64.4       116       80     0    0
      gen_instr_scan[0].i_instr_scan|                             10.7        23        0     0    0
      gen_instr_scan[1].i_instr_scan|                              5.3        10        0     0    0
      ras_gen.i_ras|                                              59.2        71      130     0    0
    id_stage_i|                                                  472.8       732      313     0    0
      genblk1.genblk1[0].compressed_decoder_i|                   127.0       198        0     0    0
      genblk2[0].decoder_i|                                      262.5       521        0     0    0
    issue_stage_i|                                              6099.8      7752     4786    20    2
      i_issue_read_operands|                                    3810.4      5392     1859    20    2
      i_scoreboard|                                             2289.3      2360     2927     0    0
    gen_cache_wt.i_cache_subsystem|                             5776.3      8219     3028    72    2
      i_cva6_icache|                                             268.7       364      163    24    0
      i_adapter|                                                 470.2       650      710     0    0
      i_wt_dcache|                                              5037.4      7205     2155    48    2
```
- ~02:34 The pacman install had not installed anything after about 12 min (probably waiting at a prompt). Fetching xPack GCC 15.2 and oss-cad-suite 2026-12-27 into ~/FYP/tools instead.

## Phase 2 (in parallel while waiting): EKF kernel written, host accuracy MEASURED
Code: ara branch fyp-ekf, apps/fyp_ekf/ (kernel/ekf_scalar.c, ekf_vector.c, ekf_model.h, main.c). Host test: swaprun/ekf/accuracy.c -> accuracy.log
- int32: P in Q7.24, F in Q1.30, int64 accumulate, states scaled by 1 / 2^-3 / 2^-7 (p/v/theta).
- max error relative to sigma_i*sigma_j vs double: 100 steps 1.8e-6, 1000 steps 1.1e-5 (predict only);
  100,000 steps with a GPS update every 100 steps 1.5e-4 (fp32: 5.2e-5). Symmetric, positive definite every step. int32 kept.
- Limit: |P| reached 64.5 of 128 after 10 s without updates; a longer outage overflows (no saturation in the kernel).
- The update step in that test is done in double; it is not part of the kernel.
- 02:40 Your pacman install finished (Verilator 5.054, riscv64-elf-gcc 16.2.0, clang 23.1.7). Using these; my downloads stopped (partial files left in ~/FYP/tools/dl).

## ~02:52 Trimmed core re-checked in simulation on this machine -- MEASURED
Scripts: swaprun/sim/ (build_tests.sh, build_ref.sh, build_ref1.sh, build.sh, run.sh, one.sh); Verilator 5.054 with --no-assert
(the RTL's one-hot assertion fires at time 0 with randomised reset); 142 programs (135 riscv-tests + 7 benchmarks).
- noalt fix5 vs the original RTL with the same features removed (same config, FpgaEn=1): 142/142 identical bus traces, seeds 3 and 0.
  Both pass 130; the 12 failures are identical on both (5 fail on the untouched CVA6 too, 7 are rv64si, S-mode removed).
- Untouched CVA6 RTL (all features): 137/142.

## Phase 1b: original untrimmed cv64a6_imafdc_sv39 (FpgaEn=1, FpgaAlteraEn=0, nothing removed)
- 02:22-02:54 sv2v conversion (orig/conv.sh, about 30 min); fix scripts applied unchanged, no adapting needed -> orig/cva6_orig_fix.v
- ~03:00 simulation PASSED (measured): 142/142 identical bus traces and cycle counts vs the original RTL with FpgaEn=1, seeds 3 and 0.
  Both pass 137; the same 5 fail on both.
- 03:02 synthesis/fit started: run_orig.sh (project fit_orig/, log run_orig.log)
- 03:11 OUT OF MEMORY: I ran the Ara verilate (verilator_bin 8.2 GB) alongside quartus_map of the original core (and a cargo build was running). The kernel killed verilator and systemd then killed the whole Claude app, so the session and quartus_map died. Since 03:2x: one heavy job at a time, each in its own systemd user unit with a memory cap.

## 03:46 Phase 1b result: the original core DOES NOT FIT on 5CSXFC6D6F31C6 -- MEASURED
run_orig.sh: map 949 s OK; fit failed after 766 s (Error 11802 "Can't fit design in device", final fitting attempt
unsuccessful: placement succeeded, routing did not). One attempt, run9 settings; other seeds/settings not tried.
Synthesis estimate 39,363 ALMs. In the failed fit: 39,953 / 41,910 ALMs (95 %), LABs 4,141 / 4,191 (99 %),
registers 19,084, RAM blocks 96 (554,016 bits), DSP 22. Fmax: none (no routed design).

## Phase 1c: original vs trimmed, same chip, same settings
| | original (nothing removed) | trimmed (run9) |
|---|---|---|
| Fits | NO (routing failed) | yes |
| ALMs, synthesis estimate | 39,363 | 33,367 |
| ALMs in fitter | 39,953 (95 %, failed fit) | 33,553 (80 %) |
| LABs (of 4,191) | 4,141 (99 %) | 3,927 (94 %) |
| Registers (fitter) | 19,084 | 16,804 |
| RAM blocks / bits | 96 / 554,016 | 96 / 554,016 |
| DSP | 22 | 22 |
| Fmax slow 85C / 0C | none | 27.16 / 27.66 MHz |
| Simulation (142 programs) | identical to its reference, 137 pass | identical to its reference, 130 pass (7 S-mode tests fail: S-mode removed) |

Per block, from the synthesis reports (ALUTs, registers; before fitting). swaprun/compare_blocks.txt:
```
block                                                orig ALUT trim ALUT orig reg trim reg orig DSP trim DSP
cva6_fit_top                                             59500     49761    19086    14629       22       22
  i_cva6                                                 59499     49760    19086    14629       22       22
    commit_stage_i                                         135       132        0        0        0        0
    controller_i                                             4         3        0        0        0        0
    csr_regfile_i                                         5106      4559     1661     1209        2        2
    ex_stage_i                                           32667     25098     8147     4651       16       16
      aes_gen.aes_i                                       2232         -        0        -        0        -
      alu_wrapper_i                                       2327      2053        0        0        0        0
      branch_unit_i                                        232       232        0        0        0        0
      csr_buffer_i                                           1         1       13       13        0        0
      fpu_gen.fpu_i                                      13286     13290     2243     2243        5        5
      lsu_i                                               9624      5573     5395     1980        2        2
      i_mult                                              2375      2348      415      415        9        9
    i_frontend                                            3176      3150     1854     1845        0        0
      bht_gen.i_bht                                       1083      1083      384      384        0        0
      btb_gen.i_btb                                        139       139        0        0        0        0
      i_instr_queue                                        707       703     1030     1022        0        0
      i_instr_realign                                      116       115       80       80        0        0
      gen_instr_scan[0].i_instr_scan                        22        23        0        0        0        0
      gen_instr_scan[1].i_instr_scan                        10        10        0        0        0        0
      ras_gen.i_ras                                         71        71      130      130        0        0
    id_stage_i                                             816       732      276      272        0        0
      genblk1.genblk1[0].compressed_decoder_i              198       198        0        0        0        0
      genblk2[0].decoder_i                                 608       521        0        0        0        0
    issue_stage_i                                         7903      7742     4229     4225        2        2
      i_issue_read_operands                               5513      5382     1820     1816        2        2
      i_scoreboard                                        2390      2360     2409     2409        0        0
    gen_perf_counter.perf_counters_i                       911         -      414        -        0        -
    gen_cache_wt.i_cache_subsystem                        8655      8219     2505     2427        2        2
      i_cva6_icache                                        384       364      138      137        0        0
      i_adapter                                            650       650      710      710        0        0
      i_wt_dcache                                         7621      7205     1657     1580        2        2
```

## Ara model build
- 03:55 Verilator 5.054 failed: verilator_bin on the lane block used 12 GB RAM + 53 GB swap and was OOM-killed (inside its own capped unit; nothing else affected).
- 04:07 built Verilator 5.008 (with CVA6's patch) in ~/FYP/tools/verilator-v5.008, the version the earlier Ara results used.
- 04:10-05:05 the 5.008 build failed (g++ crashed on two 450 MB generated files). Cause was MINE: I had fetched Ara's
  dependencies without `make -C hardware apply-patches`, so the simulated main memory was unrolled word by word.
  The 5.054 out-of-memory failure was probably the same cause, not 5.054 itself (not re-checked).
- 05:13 with the tech_cells_generic patch applied: model for 2 lanes VLEN 256, NO Ara source changes, built in 2 min 48 s.

## 05:2x Phase 2: EKF on unmodified Ara, 2 lanes, VLEN 256 (LMUL 2) -- MEASURED in Verilator 5.008
Command: ara/fyp-notes/run-ekf.sh 2_lanes_vlen256 {app,sim}; log ara/fyp-notes/logs/ekf-vlen256.log. Same binary, compiler
(clang 23.1.7) and flags for all kernels; each kernel run once to warm caches, then timed. Vector result == dense == sparse, 0 mismatches.
| N | scalar int32 dense | scalar int32 sparse | scalar fp32 | vector int32 | speedup vs dense / sparse / fp32 |
|---|---|---|---|---|---|
| 9 | 18,904 | 13,995 | 16,063 | 5,625 | 3.36x / 2.48x / 2.85x |
| 15 | 79,035 | 31,130 | 65,718 | 17,815 | 4.43x / 1.74x / 3.68x |
- Scalar functions contain no vector instructions (checked in the disassembly).
- The expected vaddr() source change for VLEN/lanes < 512 was NOT needed for this kernel: app fyp_vstress (all 32 registers
  load/store, LMUL=2 vadd on all even registers, the EKF's vwmacc/vnsra/vlse mix, vl 1..16) passed with 0 errors.
  NOT verified: masked, slide, reduction, division, floating-point vector instructions at VLEN 256.
- Same scalar kernels on OUR trimmed core (sim/obj_trim, its own testbench, clang 23 -O3, warm, mcycle), measured:
  N=9 dense 18,838 / sparse 13,986 / fp32 16,001; N=15 78,659 / 31,025 / 65,373. Within 0.6 % of the Ara-SoC scalar numbers,
  so against our core the vector kernel is 3.35x / 2.49x / 2.84x faster at N=9 IN CYCLES. Clock speed is not comparable:
  there is no Fmax for Ara (memory systems of the two testbenches also differ). ekf/main_cva6.c

## Ara full synthesis stopped (28 Dec 11:25)
- `quartus_map` of Ara alone (ara_syn/fixed.v, 2 lanes, VLEN 256) started 06:02, stopped by request.
- map.log was last written 06:09:06; nothing for over 5 h while the job stayed active (about 11 GB of the 12 GB cap, 5.6 CPU h).
- No size figures for full Ara. Log kept as ara_syn/map_full_stopped.log. 28 'uninferred RAM' messages, in the VMFPU of both lanes.
- Next: synthesis block by block, 1 h limit per job.
