# CVA6 (and Ara) with Quartus Lite on the DE10-Standard (5CSXFC6D6F31C6)

Copies of the working scripts. They use paths under `~/FYP/fyp/quartus/swaprun`, where they were run;
`trim/conv.sh` has the paths of the machine it was first run on.

- `trim/`: trimmed config (MmuPresent=0, RVS=0, ZKN=0, PerfCounterEn=0, FpgaEn=1), conversion, the
  fix scripts (regfile, scoreboard, buffers, rams2, lsu) and the fit script `run9.sh`
- `original/`: conversion and fit of the untrimmed config
- `sim/`: Verilator testbench comparing converted and original RTL
- `ekf/`: fixed-point accuracy check and the scalar kernels on CVA6
- `ara/`: synthesis of Ara alone, whole and block by block (RTL edits are on branch `fyp-ekf` of the Ara repo)
- `results/`: night log, fit summaries, simulation results

Generated Verilog, Quartus databases and reports are left out.
