"""Lightweight thermo helpers for DIY skew-T background (no MetPy)."""

from __future__ import annotations

import numpy as np

# Gas constants / references (SI where noted)
_RD = 287.05  # J/(kg·K) dry air
_CP = 1004.0  # J/(kg·K)
_P0 = 1000.0  # hPa reference
_L = 2.5e6  # J/kg latent heat (approx)
_EPS = 0.622


def theta(t_c: np.ndarray | float, p_hpa: np.ndarray | float) -> np.ndarray:
    """Potential temperature (K) from T (°C) and p (hPa)."""
    t_k = np.asarray(t_c, dtype=float) + 273.15
    p = np.asarray(p_hpa, dtype=float)
    return t_k * (_P0 / p) ** (_RD / _CP)


def t_from_theta(theta_k: np.ndarray | float, p_hpa: np.ndarray | float) -> np.ndarray:
    """Temperature (°C) along a dry adiabat of constant θ (K)."""
    th = np.asarray(theta_k, dtype=float)
    p = np.asarray(p_hpa, dtype=float)
    t_k = th * (p / _P0) ** (_RD / _CP)
    return t_k - 273.15


def saturation_vapor_pressure_hpa(t_c: np.ndarray | float) -> np.ndarray:
    """Bolton (1980) saturation vapor pressure over water (hPa)."""
    t = np.asarray(t_c, dtype=float)
    return 6.112 * np.exp(17.67 * t / (t + 243.5))


def mixing_ratio_from_td(td_c: np.ndarray | float, p_hpa: np.ndarray | float) -> np.ndarray:
    """Water vapor mixing ratio (g/kg) from dewpoint (°C) and pressure (hPa)."""
    e = saturation_vapor_pressure_hpa(td_c)
    p = np.asarray(p_hpa, dtype=float)
    w = _EPS * e / np.maximum(p - e, 1e-6)
    return 1000.0 * w


def t_from_mixing_ratio(w_gkg: float, p_hpa: np.ndarray | float) -> np.ndarray:
    """Temperature (°C) where saturation mixing ratio equals ``w_gkg`` (g/kg)."""
    p = np.asarray(p_hpa, dtype=float)
    w = w_gkg / 1000.0
    e = w * p / (_EPS + w)
    # invert Bolton: e = 6.112 exp(17.67 T / (T+243.5))
    e = np.maximum(e, 1e-6)
    ln = np.log(e / 6.112)
    t = 243.5 * ln / (17.67 - ln)
    return t


def moist_adiabat_t(
    t0_c: float,
    p0_hpa: float,
    p_hpa: np.ndarray,
) -> np.ndarray:
    """Approximate moist adiabat T(°C) by iterative integration (background grid only)."""
    p = np.asarray(p_hpa, dtype=float)
    # integrate from p0 downward/upward along sorted pressures
    order = np.argsort(p)[::-1]  # high → low pressure
    p_sorted = p[order]
    t = np.empty_like(p_sorted)
    # start at nearest level to p0
    i0 = int(np.argmin(np.abs(p_sorted - p0_hpa)))
    t[i0] = float(t0_c)
    for i in range(i0 - 1, -1, -1):
        t[i] = _step_moist(t[i + 1], p_sorted[i + 1], p_sorted[i])
    for i in range(i0 + 1, p_sorted.size):
        t[i] = _step_moist(t[i - 1], p_sorted[i - 1], p_sorted[i])
    out = np.empty_like(t)
    out[order] = t
    return out


def _step_moist(t_c: float, p_from: float, p_to: float) -> float:
    """One moist-adiabatic step (pseudo-adiabatic, Bolton e_s)."""
    t_k = t_c + 273.15
    e_s = float(saturation_vapor_pressure_hpa(t_c))
    w_s = _EPS * e_s / max(p_from - e_s, 1e-6)
    # dT/dp ≈ (Rd T / p) * (1 + L ws / Rd T) / (Cp + L^2 ws (eps+ws) / (Rd T^2))
    num = (_RD * t_k / p_from) * (1.0 + _L * w_s / (_RD * t_k))
    den = _CP + (_L**2 * w_s * (_EPS + w_s)) / (_RD * t_k**2)
    dtdp = num / den  # K/hPa
    return t_c + dtdp * (p_to - p_from)
