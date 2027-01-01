"""Compact NOAA solar position. Mirrored line for line in app/src/lib/solar.js (parity tested)."""
import numpy as np


def position(utc_seconds, lat, lon):
    """Return (elevation_deg, azimuth_deg clockwise from north) for unix UTC seconds. No refraction."""
    jd = np.asarray(utc_seconds, float) / 86400.0 + 2440587.5
    t = (jd - 2451545.0) / 36525.0
    r = np.pi / 180
    l0 = (280.46646 + t * (36000.76983 + 0.0003032 * t)) % 360
    m = (357.52911 + t * (35999.05029 - 0.0001537 * t)) * r
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    c = (np.sin(m) * (1.914602 - t * (0.004817 + 0.000014 * t)) + np.sin(2 * m) * (0.019993 - 0.000101 * t)
         + np.sin(3 * m) * 0.000289)
    om = (125.04 - 1934.136 * t) * r
    lam = (l0 + c - 0.00569 - 0.00478 * np.sin(om)) * r
    eps = (23.439291 - 0.0130042 * t + 0.00256 * np.cos(om)) * r
    dec = np.arcsin(np.sin(eps) * np.sin(lam))
    y = np.tan(eps / 2) ** 2
    l = l0 * r
    eot = 4 / r * (y * np.sin(2 * l) - 2 * e * np.sin(m) + 4 * e * y * np.sin(m) * np.cos(2 * l)
                   - 0.5 * y * y * np.sin(4 * l) - 1.25 * e * e * np.sin(2 * m))
    minutes = (np.asarray(utc_seconds, float) % 86400) / 60
    ha = ((minutes + eot + 4 * lon) / 4 - 180) * r
    la = lat * r
    sin_el = np.sin(la) * np.sin(dec) + np.cos(la) * np.cos(dec) * np.cos(ha)
    el = np.arcsin(np.clip(sin_el, -1, 1))
    az = np.arctan2(-np.sin(ha) * np.cos(dec), np.sin(dec) * np.cos(la) - np.cos(dec) * np.cos(ha) * np.sin(la))
    return el / r, (az / r) % 360


def cos_incidence(el, az, tilt, azimuth):
    r = np.pi / 180
    z = (90 - np.asarray(el)) * r
    return np.maximum(0.0, np.cos(z) * np.cos(tilt * r) + np.sin(z) * np.sin(tilt * r) * np.cos((np.asarray(az) - azimuth) * r))


def clear_poa(el, cosi):
    """Clear-sky plane-of-array irradiance, W/m2. Simple Haurwitz-type beam plus isotropic diffuse.
    Used only as a brightness scale, never as a measurement."""
    s = np.maximum(np.sin(np.asarray(el) * np.pi / 180), 1e-3)
    beam = 1100.0 * np.exp(-0.17 / s)
    return beam * cosi + 90.0 * np.sqrt(s)
