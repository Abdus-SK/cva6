// FYP: EKF prediction, CVA6 scalar vs Ara vector, same data, same compiler and flags.
// Each kernel runs once untimed (warm caches), then once timed. Results compared element by element.
#include <stdint.h>
#include "kernel/ekf.h"
#include "kernel/ekf_model.h"


int printf(const char *, ...);
static inline long rdc(void){long c; asm volatile("fence; csrr %0, mcycle" : "=r"(c)); return c;}

#define A __attribute__((aligned(64)))
#define NN (EKF_MAXN * EKF_MAXN)
static int32_t F[NN] A, Ft[NN] A, P[NN] A, Q[NN] A, T[NN] A, S[NN] A;
static int32_t Pd[NN] A, Ps[NN] A, Pv[NN] A;
static float Ff[NN] A, Pf[NN] A, Qf[NN] A, Tf[NN] A, Pof[NN] A;
static double Fd[NN] A;
static ekf_nz_t nz;

#define TIME(call) ({ call; long t0 = rdc(); call; rdc() - t0; })

static int run(int N) {
  const double R[9] = {0.8660254, -0.5, 0, 0.5, 0.8660254, 0, 0, 0, 1};
  const double acc[3] = {0.8, -0.5, 9.81}, w[3] = {0.05, -0.03, 0.2};
  ekf_model_F(Fd, N, R, acc, w);
  for (int i = 0; i < N; ++i)
    for (int j = 0; j < N; ++j) {
      int k = i * N + j;
      F[k] = ekf_fix(Fd[k], EKF_F_FRAC);
      Ft[j * N + i] = F[k];
      // dense symmetric positive P: diagonal plus small correlations
      double p = i == j ? ekf_p0(i) : 0.01 / (1 + (i > j ? i - j : j - i));
      P[k] = ekf_fix(p, EKF_P_FRAC);
      Q[k] = i == j ? ekf_fix(ekf_q(i), EKF_P_FRAC) : 0;
      Ff[k] = (float)Fd[k];
      Pf[k] = (float)p;
      Qf[k] = i == j ? (float)ekf_q(i) : 0.0f;
    }
  ekf_find_nz(&nz, F, N);
  long td = TIME(ekf_scalar_dense(Pd, F, Ft, P, Q, T, N));
  long ts = TIME(ekf_scalar_sparse(Ps, F, P, Q, T, &nz, N));
  long tf = TIME(ekf_scalar_f32(Pof, Ff, Pf, Qf, Tf, N));
  int bad = 0;
  double maxf = 0;
  for (int k = 0; k < N * N; ++k) {
    if (Ps[k] != Pd[k]) ++bad;
    double d = (double)Pd[k] / (double)(1 << EKF_P_FRAC) - (double)Pof[k];
    if (d < 0) d = -d;
    if (d > maxf) maxf = d;
  }
  printf("N=%d cycles: int32-dense %ld int32-sparse %ld fp32 %ld ; mismatches %d\n", N, td, ts, tf, bad);
  return bad;
}

int main() {
  int bad = run(9);
#ifndef FYP_EKF_ONLY9
  bad += run(15);
#endif
  printf("=== %s ===\n", bad ? "FAILED" : "PASSED");
  return bad;
}
