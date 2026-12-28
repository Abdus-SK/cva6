// Host check: int32 fixed-point EKF prediction vs double over many steps (same model as the target).
// Predict only for UPDATE steps, then a position+velocity (GPS) update done in double on both
// covariances (the update is NOT part of the fixed-point kernel), repeated.
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "kernel/ekf.h"
#include "kernel/ekf_model.h"
#define N 9
static void gps_update(double *P, int m) {  // sequential scalar updates of state m
  double r = (m < 3 ? 1.0 : 0.01) / (ekf_scale(m) * ekf_scale(m)), S = P[m * N + m] + r, K[N], row[N];
  for (int i = 0; i < N; ++i) { K[i] = P[i * N + m] / S; row[i] = P[m * N + i]; }
  for (int i = 0; i < N; ++i) for (int j = 0; j < N; ++j) P[i * N + j] -= K[i] * row[j];
}
static int chol_ok(const double *P) {
  double L[N * N] = {0};
  for (int i = 0; i < N; ++i) for (int j = 0; j <= i; ++j) {
    double s = P[i * N + j];
    for (int k = 0; k < j; ++k) s -= L[i * N + k] * L[j * N + k];
    if (i == j) { if (s <= 0) return 0; L[i * N + i] = sqrt(s); } else L[i * N + j] = s / L[j * N + j];
  }
  return 1;
}
static void run(int steps, int update, int use_float) {
  double Fd[N * N], Pd[N * N], Po[N * N], T[N * N];
  int32_t F[N * N], Ft[N * N], P[N * N], Pn[N * N], Q[N * N], Ti[N * N];
  float Ff[N * N], Pf[N * N], Pfn[N * N], Qf[N * N], Tf[N * N];
  for (int i = 0; i < N * N; ++i) {
    int d = i / N == i % N;
    Pd[i] = d ? ekf_p0(i / N) : 0; P[i] = ekf_fix(Pd[i], EKF_P_FRAC); Pf[i] = Pd[i];
    Q[i] = d ? ekf_fix(ekf_q(i / N), EKF_P_FRAC) : 0; Qf[i] = d ? ekf_q(i / N) : 0;
  }
  double max_rel = 0, max_abs = 0, max_val = 0; int asym = 0, notpd = 0;
  for (int s = 0; s < steps; ++s) {
    double t = s * EKF_DT, yaw = 0.2 * t;
    double R[9] = {cos(yaw), -sin(yaw), 0, sin(yaw), cos(yaw), 0, 0, 0, 1};
    double acc[3] = {2.0 * sin(0.7 * t), 1.5 * cos(0.4 * t), 9.81}, w[3] = {0.1 * sin(t), 0.1 * cos(t), 0.2};
    ekf_model_F(Fd, N, R, acc, w);
    for (int i = 0; i < N; ++i) for (int j = 0; j < N; ++j) {
      F[i * N + j] = ekf_fix(Fd[i * N + j], EKF_F_FRAC); Ft[j * N + i] = F[i * N + j]; Ff[i * N + j] = Fd[i * N + j]; }
    for (int i = 0; i < N; ++i) for (int j = 0; j < N; ++j) { double a = 0; for (int k = 0; k < N; ++k) a += Fd[i * N + k] * Pd[k * N + j]; T[i * N + j] = a; }
    for (int i = 0; i < N; ++i) for (int j = 0; j < N; ++j) { double a = 0; for (int k = 0; k < N; ++k) a += T[i * N + k] * Fd[j * N + k]; Po[i * N + j] = a; }
    for (int i = 0; i < N; ++i) for (int j = 0; j < N; ++j) Pd[i * N + j] = 0.5 * (Po[i * N + j] + Po[j * N + i]) + (i == j ? ekf_q(i) : 0);
    if (use_float) { ekf_scalar_f32(Pfn, Ff, Pf, Qf, Tf, N); memcpy(Pf, Pfn, sizeof Pf); }
    else { ekf_scalar_dense(Pn, F, Ft, P, Q, Ti, N); memcpy(P, Pn, sizeof P); }
    double X[N * N];
    for (int i = 0; i < N * N; ++i) X[i] = use_float ? Pf[i] : (double)P[i] / (1 << EKF_P_FRAC);
    for (int i = 0; i < N; ++i) for (int j = 0; j < N; ++j) {
      double e = fabs(X[i * N + j] - Pd[i * N + j]);
      double rel = e / sqrt(Pd[i * N + i] * Pd[j * N + j]);  // relative to sigma_i*sigma_j
      if (e > max_abs) max_abs = e;
      if (rel > max_rel) max_rel = rel;
      if (fabs(Pd[i * N + j]) > max_val) max_val = fabs(Pd[i * N + j]);
      if (X[i * N + j] != X[j * N + i]) ++asym;
    }
    if (!chol_ok(X)) ++notpd;
    if (update && (s + 1) % update == 0) {
      for (int m = 0; m < 6; ++m) gps_update(Pd, m);
      for (int m = 0; m < 6; ++m) gps_update(X, m);
      for (int i = 0; i < N; ++i) for (int j = i + 1; j < N; ++j) X[i * N + j] = X[j * N + i] = 0.5 * (X[i * N + j] + X[j * N + i]);
      for (int i = 0; i < N * N; ++i) { if (use_float) Pf[i] = X[i]; else P[i] = ekf_fix(X[i], EKF_P_FRAC); }
    }
  }
  printf("%-5s steps=%6d update_every=%4d  max err/(sigma_i sigma_j)=%.2e  max abs err=%.2e  max |P|=%.1f (int32 limit %d)  asymmetric=%d  not-positive-definite steps=%d\n",
         use_float ? "fp32" : "int32", steps, update, max_rel, max_abs, max_val, 1 << (31 - EKF_P_FRAC), asym, notpd);
}
int main(void) {
  int cases[][2] = {{100, 0}, {300, 0}, {1000, 0}, {100000, 100}};
  for (int c = 0; c < 4; ++c) for (int f = 0; f < 2; ++f) run(cases[c][0], cases[c][1], f);
  return 0;
}
