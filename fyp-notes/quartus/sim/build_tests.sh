#!/bin/bash
# Build riscv-tests (-p environment) and the benchmarks into sim/tests/*.elf,*.bin
set -eu
T="$HOME/FYP/tools/riscv-tests"; O="$HOME/FYP/fyp/quartus/swaprun/sim/tests"; P=riscv64-elf-
mkdir -p "$O"; rm -f "$O"/*
for s in ui um ua uf ud uc mi si; do
  for src in "$T"/isa/rv64$s/*.S; do n=rv64$s-p-$(basename "$src" .S)
    ${P}gcc -march=rv64g -mabi=lp64 -static -mcmodel=medany -fvisibility=hidden -nostdlib -nostartfiles \
      -I"$T/env/p" -I"$T/isa/macros/scalar" -T"$T/env/p/link.ld" "$src" -o "$O/$n.elf" 2>"$O/$n.err" && rm "$O/$n.err" || echo "not built: $n"
  done
done
# printf in the benchmarks goes to the testbench's character port instead of a host syscall
B="$O/common"; mkdir -p "$B"; cp "$T"/benchmarks/common/* "$B/"
python3 - "$B/syscalls.c" <<'PY'
import sys,re
p=sys.argv[1]; s=open(p).read()
a=s.index('static uintptr_t syscall('); b=s.index('\n}\n',a)+3
s=s[:a]+'''static uintptr_t syscall(uintptr_t which, uint64_t arg0, uint64_t arg1, uint64_t arg2)
{
  if (which == SYS_write) { const char* c = (const char*)arg1; for (uint64_t i = 0; i < arg2; i++) *(volatile char*)0x10000000 = c[i]; }
  return arg2;
}
'''+s[b:]
open(p,'w').write(s)
PY
for b in median qsort rsort towers vvadd multiply dhrystone; do
  inc=(-I"$B" -I"$T/env" -I"$T/benchmarks/$b")
  ${P}gcc -march=rv64gc -mabi=lp64d -DPREALLOCATE=1 -mcmodel=medany -static -std=gnu99 -O2 -ffast-math -fno-common -fno-builtin-printf -fno-tree-loop-distribute-patterns -Wno-implicit-int -Wno-implicit-function-declaration "${inc[@]}" \
    "$T"/benchmarks/$b/*.c "$B/syscalls.c" "$B/crt.S" -nostdlib -nostartfiles -lm -lgcc -T "$B/test.ld" -o "$O/bench-$b.elf" 2>"$O/bench-$b.err" && rm "$O/bench-$b.err" || { echo "not built: bench-$b"; head -5 "$O/bench-$b.err"; }
done
for e in "$O"/*.elf; do ${P}objcopy -O binary "$e" "${e%.elf}.bin"; done
echo "built $(ls "$O"/*.bin | wc -l) programs"
