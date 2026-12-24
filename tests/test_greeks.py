import numpy as np, pytest
import greeks as g
G = [(S, K, T, v, c) for S in (80., 100., 120.) for K in (100.,) for T in (5/365, .1, 1.) for v in (.12, .4) for c in (True, False)]

@pytest.mark.parametrize("S,K,T,v,c", G)
def test_second_order_greeks_match_finite_differences(S, K, T, v, c):
    h = 1e-4
    assert g.gamma(S, K, T, v) == pytest.approx((g.delta(S+h, K, T, v, c) - g.delta(S-h, K, T, v, c)) / (2*h), abs=1e-6)
    assert g.vanna(S, K, T, v) == pytest.approx((g.delta(S, K, T, v+1e-5, c) - g.delta(S, K, T, v-1e-5, c)) / 2e-5, abs=1e-4)
    e = T * 1e-5
    assert g.charm(S, K, T, v) == pytest.approx((g.delta(S, K, T-e, v, c) - g.delta(S, K, T+e, v, c)) / (2*e), abs=1e-3)

def test_story_signs_for_otm_put():
    # Dealer short an OTM put is short delta-hedge stock. IV down or time passing must mean dealer BUYS.
    S, K, T, v = 100., 90., 20/365, .25
    dealer = -1  # short the put
    # shares needed to hedge = -dealer*delta ; buying = change in that
    buy_iv_down = -dealer * g.vanna(S, K, T, v) * (-0.01)
    buy_time = -dealer * g.charm(S, K, T, v) * (1/365)
    assert g.delta(S, K, T, v, False) * -dealer < 0      # hedge is short stock
    assert buy_iv_down > 0 and buy_time > 0
