import pandas as pd
import pandas_market_calendars as mcal

def sessions(a="1980-01-01", b="2026-12-31"):
    return mcal.get_calendar("NYSE").schedule(a, b).index.as_unit("ns")

def opex_dates(ses):
    out = []
    for m in pd.period_range(ses[0], ses[-1], freq="M"):
        f = pd.date_range(m.start_time, m.end_time, freq="W-FRI")[2]
        if f > ses[-1]: break
        out.append(f if f in ses else ses[ses < f][-1])
    return pd.DatetimeIndex(out).as_unit("ns")
