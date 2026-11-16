# FPGA work

cva6-cv64-fpga-files.txt: the 224 files added to Vivado (Flist.cva6 225, minus drop.txt 7, plus 6 FPGA memory files; see CVA6 Makefile fpga_filter and fpga_src).
vivado-v1-cv64/: Vivado 2019.1 out-of-context synthesis of unmodified cv64a6_imafdc_sv39 on xc7a100tcsg324-1 (Nexys A7-100T), 16 Nov 2026.
Result: 53885 LUTs (85%), 23842 FFs (19%), 36 BRAM (27%), 27 DSP (11%); 0 errors, 0 critical warnings, 0 black boxes; timing estimate WNS -8.617 ns at 50 MHz.
