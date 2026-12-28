// AXI4 memory model + run control for CVA6. Usage: sim prog.bin tohost_addr [seed] [trace.txt] [maxcycles]
#include "Vtb_top.h"
#include "verilated.h"
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <vector>
#include <deque>
#include <cstring>
double sc_time_stamp() { return 0; }
static const uint64_t BASE = 0x80000000ULL, SIZE = 16 << 20;
static std::vector<uint8_t> mem(SIZE, 0);
template <class W> static uint64_t get(const W& w, int lo, int n) {
  uint64_t v = 0; for (int i = 0; i < n; i++) v |= (uint64_t)((w[(lo + i) >> 5] >> ((lo + i) & 31)) & 1) << i; return v; }
template <class W> static void put(W& w, int lo, int n, uint64_t v) {
  for (int i = 0; i < n; i++) { uint32_t m = 1u << ((lo + i) & 31); if ((v >> i) & 1) w[(lo + i) >> 5] |= m; else w[(lo + i) >> 5] &= ~m; } }
static uint64_t rd64(uint64_t a) { uint64_t v = 0; a &= ~7ULL; if (a >= BASE && a + 8 <= BASE + SIZE) memcpy(&v, &mem[a - BASE], 8); return v; }
static void wr(uint64_t a, uint64_t d, unsigned strb) { a &= ~7ULL; if (a >= BASE && a + 8 <= BASE + SIZE) for (int i = 0; i < 8; i++) if (strb >> i & 1) mem[a - BASE + i] = d >> (8 * i); }
struct Aw { uint64_t addr; unsigned id, len, size, burst, lock, atop; unsigned beat; };
struct Wb { uint64_t data; unsigned strb, last; };
struct Rb { uint64_t data, due; unsigned id, last, resp; };
struct Bb { uint64_t due; unsigned id, resp; };
static uint64_t next_addr(uint64_t a, unsigned len, unsigned size, unsigned burst, unsigned i) {
  uint64_t n = 1u << size;
  if (burst == 0) return a;
  uint64_t al = a & ~(n - 1);
  if (burst == 2) { uint64_t span = n * (len + 1), low = a & ~(span - 1); return low + ((al - low + n * i) % span); }
  return i ? al + n * i : a;
}
static uint64_t amo(unsigned atop, uint64_t old, uint64_t in, int bytes) {
  int sh = 64 - 8 * bytes; uint64_t uo = old << sh, ui = in << sh; int64_t so = (int64_t)uo, si = (int64_t)ui;
  if ((atop >> 4) == 3) return in;
  switch (atop & 7) {
    case 0: return old + in; case 1: return old & ~in; case 2: return old ^ in; case 3: return old | in;
    case 4: return so > si ? old : in; case 5: return so < si ? old : in; case 6: return uo > ui ? old : in; default: return uo < ui ? old : in; }
}
int main(int argc, char** argv) {
  Verilated::commandArgs(argc, argv);
  if (argc < 3) return 2;
  FILE* f = fopen(argv[1], "rb"); if (!f) { perror("bin"); return 2; }
  size_t got = fread(mem.data(), 1, SIZE, f); fclose(f);
  uint64_t tohost = strtoull(argv[2], 0, 0);
  unsigned seed = argc > 3 ? atoi(argv[3]) : 0;
  FILE* tr = (argc > 4 && strcmp(argv[4], "-")) ? fopen(argv[4], "w") : nullptr;
  uint64_t maxc = argc > 5 ? strtoull(argv[5], 0, 0) : 2000000;
  uint32_t rng = seed * 2654435761u + 1; auto rnd = [&](unsigned n) { rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5; return rng % n; };
  Vtb_top* t = new Vtb_top;
  std::deque<Aw> aws; std::deque<Wb> ws; std::deque<Rb> rs; std::deque<Bb> bs;
  uint64_t exitv = 0, narn = 0, nw = 0; bool rv = false, bv = false;
  t->clk_i = 0; t->rst_ni = 0;
  for (int i = 0; i < 210 / 32 + 1; i++) t->noc_resp_i[i] = 0;
  uint64_t resv = ~0ULL; bool scok = true;   // exclusive-access monitor for LR/SC
  uint64_t c;
  for (c = 0; c < maxc; c++) {
    if (c == 50) t->rst_ni = 1;
    bool awr = !seed || rnd(4), arr = !seed || rnd(4), wrdy = !seed || rnd(4);
    if (!rv && !rs.empty() && rs.front().due <= c && (!seed || rnd(3))) rv = true;
    if (!bv && !bs.empty() && bs.front().due <= c && (!seed || rnd(3))) bv = true;
    auto& q = t->noc_resp_i;
    put(q, 209, 1, awr); put(q, 208, 1, arr); put(q, 207, 1, wrdy);
    put(q, 206, 1, bv);
    if (bv) { put(q, 136 + 66, 4, bs.front().id); put(q, 136 + 64, 2, bs.front().resp); put(q, 136, 64, 0); }
    put(q, 135, 1, rv);
    if (rv) { put(q, 131, 4, rs.front().id); put(q, 67, 64, rs.front().data); put(q, 65, 2, rs.front().resp); put(q, 64, 1, rs.front().last); put(q, 0, 64, 0); }
    t->clk_i = 0; t->eval();
    auto& o = t->noc_req_o;
    bool live = c >= 50;
    bool arh = live && get(o, 1, 1) && arr, awh = live && get(o, 302, 1) && awr, wh = live && get(o, 164, 1) && wrdy;
    bool rh = rv && get(o, 0, 1), bh = bv && get(o, 163, 1);
    Aw ar{}, aw{}; Wb w{};
    if (arh) { ar.id = get(o, 2 + 157, 4); ar.addr = get(o, 2 + 93, 64); ar.len = get(o, 2 + 85, 8); ar.size = get(o, 2 + 82, 3); ar.burst = get(o, 2 + 80, 2); ar.lock = get(o, 2 + 79, 1); }
    if (awh) { aw.id = get(o, 303 + 163, 4); aw.addr = get(o, 303 + 99, 64); aw.len = get(o, 303 + 91, 8); aw.size = get(o, 303 + 88, 3); aw.burst = get(o, 303 + 86, 2); aw.lock = get(o, 303 + 85, 1); aw.atop = get(o, 303 + 64, 6); }
    if (wh) { w.data = get(o, 165 + 73, 64); w.strb = get(o, 165 + 65, 8); w.last = get(o, 165 + 64, 1); }
    t->clk_i = 1; t->eval();
    if (rh) { rs.pop_front(); rv = false; }
    if (bh) { bs.pop_front(); bv = false; }
    if (arh) {
      if (ar.lock) resv = ar.addr & ~7ULL;
      narn++; if (tr) fprintf(tr, "%llu AR %llx len=%u size=%u id=%u lock=%u\n", (unsigned long long)c, (unsigned long long)ar.addr, ar.len, ar.size, ar.id, ar.lock);
      uint64_t due = c + 5 + (seed ? rnd(12) : 0);
      for (unsigned i = 0; i <= ar.len; i++) rs.push_back({rd64(next_addr(ar.addr, ar.len, ar.size, ar.burst, i)), due, ar.id, i == ar.len, ar.lock});
    }
    if (awh) { if (tr) fprintf(tr, "%llu AW %llx len=%u size=%u id=%u lock=%u atop=%u\n", (unsigned long long)c, (unsigned long long)aw.addr, aw.len, aw.size, aw.id, aw.lock, aw.atop); if (aw.lock) { scok = resv == (aw.addr & ~7ULL); resv = ~0ULL; } aws.push_back(aw); }
    if (wh) ws.push_back(w);
    while (!aws.empty() && !ws.empty()) {
      Aw& a = aws.front(); Wb d = ws.front(); ws.pop_front(); nw++;
      uint64_t ad = next_addr(a.addr, a.len, a.size, a.burst, a.beat), old = rd64(ad);
      uint64_t shown = 0; for (int i = 0; i < 8; i++) if (d.strb >> i & 1) shown |= d.data & (0xffULL << (8 * i));
      if (tr) fprintf(tr, "  W %llx strb=%02x data=%llx\n", (unsigned long long)ad, d.strb, (unsigned long long)shown);
      uint64_t nd = d.data;
      if (a.atop) { int off = ad & 7 & ~((1 << a.size) - 1), by = 1 << a.size; uint64_t m = by == 8 ? ~0ULL : (1ULL << (8 * by)) - 1;
        uint64_t r = amo(a.atop, (old >> (8 * off)) & m, (d.data >> (8 * off)) & m, by) & m; nd = r << (8 * off); }
      bool drop = a.lock && !scok;
      if (!drop) { wr(ad, nd, d.strb); if (!a.lock && (ad & ~7ULL) == resv) resv = ~0ULL; }
      if (ad >= 0x10000000 && ad < 0x10000008 && (d.strb & 1)) { putchar((int)(d.data & 0xff)); fflush(stdout); }
      if ((ad & ~7ULL) == tohost && (d.strb & 1) && (d.data & 1)) exitv = d.data & 0xffffffff;
      a.beat++;
      if (d.last) {
        uint64_t due = c + 3 + (seed ? rnd(8) : 0);
        bs.push_back({due, a.id, a.lock && scok ? 1u : 0u});
        if (a.atop & 32) rs.push_back({old, due, a.id, 1, 0});
        aws.pop_front();
      }
    }
    if (exitv) break;
  }
  if (tr) fclose(tr);
  fprintf(stderr, "cycles=%llu reads=%llu wbeats=%llu exit=%llu %s\n", (unsigned long long)c, (unsigned long long)narn, (unsigned long long)nw,
          (unsigned long long)exitv, exitv == 1 ? "PASS" : exitv ? "FAIL" : "TIMEOUT");
  t->final(); delete t;
  return exitv == 1 ? 0 : 1;
}
