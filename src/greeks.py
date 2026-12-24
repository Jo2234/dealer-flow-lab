"""Black-Scholes greeks used for dealer-exposure estimates (q=r=0 forward-delta convention).

Units per one option on one share:
  delta : shares
  gamma : change in delta per $1 move
  vanna : change in delta per +1.00 change in implied vol (100 vol points)
  charm : change in delta per +1 calendar year passing (spot and IV held fixed)
"""
import numpy as np
from scipy.stats import norm

def d1d2(S, K, T, v):
    s = v * np.sqrt(T)
    d1 = (np.log(S / K) + 0.5 * v * v * T) / s
    return d1, d1 - s

def delta(S, K, T, v, call):
    d1, _ = d1d2(S, K, T, v)
    return norm.cdf(d1) - np.where(call, 0.0, 1.0)

def gamma(S, K, T, v):
    d1, _ = d1d2(S, K, T, v)
    return norm.pdf(d1) / (S * v * np.sqrt(T))

def vanna(S, K, T, v):
    d1, d2 = d1d2(S, K, T, v)
    return -norm.pdf(d1) * d2 / v

def charm(S, K, T, v):
    # delta depends on time only through T; passage of time lowers T
    d1, d2 = d1d2(S, K, T, v)
    return norm.pdf(d1) * d2 / (2 * T)
