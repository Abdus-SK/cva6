# Handoff: CVA6 + Ara on DE10-Standard (5CSXFC6D6F31C6), 28 Dec 2026
You have no memory of the earlier chat; this file is the brief. Folder: ~/FYP/fyp/quartus/swaprun.
Quartus: ~/altera_lite/25.1std/quartus/bin. sv2v: ~/sv2v-Linux/sv2v. CVA6 fork (do not edit): ~/FYP/fyp/cva6 (conversion scripts in fyp-notes/quartus).

## State
- Trimmed core: noalt/cva6_noalt_fix5.v = sv2v output + fix-regfile, fix-scoreboard, fix-buffers, noalt/fix-rams2, fix-lsu.
  Config cv64a6_imafdc_sv39 with MmuPresent=0, RVS=0, ZKN=0, PerfCounterEn=0, FpgaEn=1, FpgaAlteraEn=0.
- Simulation: 123/127 riscv-tests (the 4 others also fail on unmodified CVA6), 7 benchmarks identical to the original RTL.
  Testbench and conversion script (conv1/conv.sh): noalt/cva6-sim-test.tar.gz (paths inside need adjusting).
- run9.sh = synthesis, fit, timing of that core (log run9.log, project in fit3/). Synthesis estimate 33,367 / 41,910 ALMs, 22 DSP.
  It may still be running: check for a running quartus process before starting anything; never start a second copy.
- Older cva6_fix*.v builds used FpgaAlteraEn=1, which does NOT work. Never use or quote them (run4 to run8).

## Phase 1: CVA6 (finish first)
 a. Finish run9. Record ALMs, registers, RAM blocks, DSPs, Fmax, per-block table, slowest paths.
 b. Original untrimmed cv64a6_imafdc_sv39 (FpgaEn=1, FpgaAlteraEn=0, nothing removed): convert, simulate, synthesize on the same chip,
    same figures. Figures count even if it does not fit. The fix scripts may need adapting (the MMU adds arrays); change no features.
 c. Results table: original vs trimmed.

## Phase 2: Ara, MILESTONE 1 = EKF prediction with a measured speedup
 - Clone github.com/Abdus-SK/ara (read fyp-notes/README.md). It already runs with our CVA6 at 2 lanes, VLEN 2048, config cv64a6_imafdcv_sv39.
 - Synthesize unmodified Ara alone for Cyclone V (same figures). If it needs conversion work or will not fit, record why and continue in simulation.
 - Kernel: 9-state INS EKF prediction, P = F P F^T + Q vectorised, size N a parameter.
 - int32 fixed point (64-bit intermediates), checked against double precision over many steps; record error, keep P symmetric and positive.
   If the error is unacceptable use fp32 and say so.
 - Ara: VLEN 256, LMUL=2 for 9 elements, smallest working lane count (start at 2). VLEN 256 needs source changes:
   hardware/src/ara_pkg.sv vaddr() assumes VLEN/lanes >= 512. Work on a local branch.
 - Trim as far as possible while still faster than our core: remove only units the kernel does not use, one at a time, test and record each step.
 - Speedup: same data type, compiler, flags; warm caches; results compared element by element. Also report against scalar code that
   exploits the zeros in F, and against scalar fp32. Simulation first; board later only if it fits.
 - Ara needs CVA6 with the vector extension and accelerator interface; the converted build has these removed. About 8,500 ALMs are free
   on the DE10 beside the core, so combined fit is doubtful. Report honestly; do not remove CPU features to force it.

## Rules
- Simulation tests must pass BEFORE synthesis and before reporting size or speed of any changed design.
- Never present an estimate as a measurement. Do not delete earlier results. No pushing to GitHub. No sudo: if a tool needs it,
  try a local install under ~/FYP/tools, else note it and move on.
- Keep NIGHT-LOG.md here: each step, command, result, time, and what is not verified. End it with a short morning summary.
- Decisions that are really mine (dropping a feature, changing a requirement): note them and carry on with other work.
