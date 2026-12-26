"""Strategy families added to the factory after its first set, one section per roadmap stage.

Templates, not search: each family is a fixed encoding of a published or proposed effect with a small grid,
registered through strategy_factory.family like the built-in ones. Where an encoding deviates from its source the
rationale says so in a few words.

Importing this module registers the families; strategy_factory imports it. Registration is idempotent
(strategy_factory.family overwrites by name), and the order of the sections is the order in the registry.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import strategy_factory as sf

KNOWLEDGE_FAMILIES = (
    "turn_of_month", "pre_holiday", "payday", "january_illiquid",
    "seasonality_12m", "liquidity_premium", "small_cap", "rd_intensity",
    "short_interest", "capm_alpha",
)
PUBLISHED_FAMILIES = (
    "momentum_12_1", "momentum_9_1", "fcf_to_price", "earnings_surprise",
)
SHORT_TERM_FAMILIES = (
    "st_reversal_1d", "st_reversal_5d", "st_momentum_1d", "st_uptrend_pullback",
    "st_rsi_oversold", "st_stoch_oversold", "st_bollinger_low", "st_volume_shock",
)
COMBINED_FAMILIES = ("multi_signal", "insider_buying", "politician_buying")
ANALOG_FAMILIES = ("analog_top", "analog_stop")

# The Knowledge Library entries behind each Stage O family.
KNOWLEDGE = {
    "turn_of_month": ["qc_library:b2e0400834cd", "pwb_coded:8b0022f2370f"],
    "pre_holiday": ["qc_library:9eb436f81ad0"],
    "payday": ["pwb_coded:336bb3426a28"],
    "january_illiquid": ["qc_library:2ff4bfc415b4"],
    "seasonality_12m": ["pwb_coded:153777789290"],
    "liquidity_premium": ["qc_library:6450e56a750e"],
    "small_cap": ["qc_library:57785be8f6f4", "pwb_coded:4386f6dde875"],
    "rd_intensity": ["pwb_coded:ff2022843d1f"],
    "short_interest": ["pwb_coded:e43bdc6be336"],
    "capm_alpha": ["qc_library:0939e67287ee"],
}

# The Research Library entries each family encodes. Families registered elsewhere are listed too, so
# link_library can stamp them.
PUBLISHED = {
    "momentum_12_1": ["published:jkp:ret_12_1"],
    "momentum_9_1": ["published:jkp:ret_9_1"],
    "fcf_to_price": ["published:jkp:fcf_me"],
    "earnings_surprise": ["published:jkp:niq_su"],
    "quality_piotroski": ["published:jkp:f_score"],
    "earnings_yield": ["published:jkp:ni_me"],
    "buyback": ["published:jkp:eqnetis_at", "published:jkp:chcsho_12m"],
    "value_book": ["published:jkp:be_me"],
    "profitability": ["published:jkp:gp_at"],
    "low_investment": ["published:jkp:at_gr1"],
    "low_accruals": ["published:jkp:oaccruals_at"],
    "liquidity_premium": ["published:jkp:ami_126d"],
    "seasonality_12m": ["published:jkp:seas_1_1an"],
}


def lag(a, n):
    return {"op": "lag", "args": [a], "n": int(n)}


def LIQ(q):
    """The most liquid names: the closest this stock universe gets to 'the index', and the only ones a short
    hold should trade."""
    return sf.gt(sf.rank(sf.col("log_dollar_volume")), sf.k(q))


def ILLIQ(q):
    return sf.lt(sf.rank(sf.col("log_dollar_volume")), sf.k(q))


UPTREND = sf.gt(sf.col("price_above_sma200"), sf.k(0.5))


# Stage O: ten published effects from the Knowledge Library. The index-level effects are traded on the
# most liquid decile of stocks, and the January small-cap effect on the least liquid names, because this
# universe has no index series.
def _knowledge():
    sf.family(
        "turn_of_month", "tactical",
        "Turn-of-the-month: returns concentrate around the month boundary "
        "(Ariel 1987; Lakonishok & Smidt 1988); traded here on the most liquid "
        "decile of stocks, not the index.",
        {"last": [1, 2], "stop": [2.0, 3.0]},
        lambda p: sf.G(
            sf.and_(sf.lt(sf.col("cal_tdom_rev"), sf.k(p["last"] + 0.5)), LIQ(0.9)),
            sf.and_(sf.gt(sf.col("cal_tdom"), sf.k(3.5)), sf.lt(sf.col("cal_tdom"), sf.k(10))),
            p["stop"], 5))

    sf.family(
        "pre_holiday", "tactical",
        "Pre-holiday effect: the session before a market holiday earns abnormal "
        "returns (Ariel 1990); traded on the most liquid decile, not the index.",
        {"hold": [1, 2], "stop": [2.0, 3.0]},
        lambda p: sf.G(
            sf.and_(sf.gt(sf.col("cal_pre_holiday"), sf.k(0.5)), LIQ(0.9)),
            sf.gt(sf.col("cal_post_holiday"), sf.k(0.5)),
            p["stop"], p["hold"]))

    sf.family(
        "payday", "tactical",
        "Payday anomaly: returns are positive around the 14th-15th of the month "
        "when wages are paid (Ma & Pratt; Quantpedia payday anomaly); traded on "
        "the most liquid decile, not the index.",
        {"hold": [2, 3], "stop": [2.0, 3.0]},
        lambda p: sf.G(
            sf.and_(sf.gt(sf.col("cal_dom"), sf.k(13.5)),
                    sf.lt(sf.col("cal_dom"), sf.k(15.5)), LIQ(0.9)),
            None, p["stop"], p["hold"]))

    sf.family(
        "january_illiquid", "tactical",
        "January effect: small, illiquid names rally in January (Keim 1983; "
        "Reinganum 1983); traded here on the least liquid names, the closest "
        "available proxy for small caps.",
        {"q": [0.2, 0.3], "stop": [3.0, 5.0]},
        lambda p: sf.G(
            sf.and_(sf.gt(sf.col("cal_month"), sf.k(11.5)),
                    sf.lt(sf.col("cal_tdom_rev"), sf.k(1.5)), ILLIQ(p["q"])),
            sf.and_(sf.gt(sf.col("cal_month"), sf.k(1.5)), sf.lt(sf.col("cal_month"), sf.k(2.5))),
            p["stop"], 30))

    sf.family(
        "seasonality_12m", "momentum",
        "Twelve-month seasonality: the same calendar month's return one year ago "
        "predicts this month's return (Heston & Sadka 2008).",
        {"q": [0.9, 0.95], "stop": [3.0, 4.0]},
        lambda p: sf.G(
            sf.gt(sf.rank(lag(sf.pct(sf.col("close"), 21), 231)), sf.k(p["q"])),
            None, p["stop"], 21))

    sf.family(
        "liquidity_premium", "tactical",
        "Illiquidity premium: less liquid stocks earn higher expected returns "
        "(Amihud 2002).",
        {"q": [0.1, 0.2], "hold": [40, 60], "stop": [3.0, 5.0]},
        lambda p: sf.G(ILLIQ(p["q"]), None, p["stop"], p["hold"]))

    sf.family(
        "small_cap", "fundamental",
        "Size premium: small-capitalisation stocks outperform (Banz 1981).",
        {"q": [0.2]},
        lambda p: sf.G(sf.lt(sf.rank(sf.col("market_cap")), sf.k(p["q"])), None, 3.0, 60),
        data=("features", "daily_fundamentals", "market_cap"))   # projected 2026-09-27 (filing-date cap)

    sf.family(
        "rd_intensity", "fundamental",
        "R&D intensity: firms with high R&D to assets earn excess returns "
        "(Chan, Lakonishok & Sougiannis 2001).",
        {"q": [0.8]},
        lambda p: sf.G(sf.gt(sf.rank(sf.col("rd_to_assets")), sf.k(p["q"])), None, 3.0, 60),
        data=("features", "daily_fundamentals", "R&D expense"))   # rd_to_assets, 2026-09-27

    sf.family(
        "short_interest", "fundamental",
        "Short selling: heavily shorted stocks underperform, lightly shorted ones do not "
        "(Boehmer, Jones & Zhang 2008; Asquith, Pathak & Ritter 2005). Measured with FINRA's "
        "daily short-sale volume over 20 sessions (short_volume.py) — short selling "
        "activity, the free daily proxy for short interest.",
        {"q": [0.1, 0.2]},
        lambda p: sf.G(sf.lt(sf.rank(sf.col("short_volume_ratio_20")), sf.k(p["q"])), None, 3.0, 20),
        data=("features", "FINRA Reg SHO daily short volume"))

    sf.family(
        "capm_alpha", "momentum",
        "CAPM alpha: realised alpha relative to the market is compensated "
        "(Jensen 1968).",
        {"q": [0.8]},
        lambda p: sf.G(sf.gt(sf.rank(sf.col("alpha_252")), sf.k(p["q"])), None, 3.0, 20),
        data=("features", "risk_metrics"))   # alpha_252 from risk_metrics.alpha, 2026-09-27


# Stage L3: published signals whose post-publication evidence (JKP, dead companies included) still shows a
# t-statistic above 3.
def _published():
    sf.family(
        "momentum_12_1", "momentum",
        "Jegadeesh & Titman (1993) 12-1 month momentum; JKP post-publication "
        "long-tercile excess +0.45%/month (t 3.25, 1994-2025, dead companies "
        "included).",
        {"q": [0.8, 0.9], "stop": [3.0, 4.0]},
        lambda p: sf.G(
            sf.gt(sf.rank(lag(sf.pct(sf.col("close"), 231), 21)), sf.k(p["q"])),
            None, p["stop"], 21))

    sf.family(
        "momentum_9_1", "momentum",
        "9-1 month momentum; JKP post-publication +0.48%/month (t 3.43).",
        {"q": [0.8, 0.9], "stop": [3.0, 4.0]},
        lambda p: sf.G(
            sf.gt(sf.rank(lag(sf.pct(sf.col("close"), 168), 21)), sf.k(p["q"])),
            None, p["stop"], 21))

    sf.family(
        "fcf_to_price", "fundamental",
        "Free cash flow to price (Lakonishok, Shleifer & Vishny 1994); JKP "
        "post-publication +0.52%/month (t 4.43).",
        {"q": [0.8, 0.9], "hold": [40, 60], "stop": [3.0, 5.0]},
        lambda p: sf.G(sf.gt(sf.rank(sf.col("fcf_to_price")), sf.k(p["q"])),
                       sf.lt(sf.rank(sf.col("fcf_to_price")), sf.k(0.5)), p["stop"], p["hold"]),
        # Available since 2026-09-26: value_metrics.fcf_to_price = (OCF - capex) / market
        # cap, projected into daily_fundamentals. The same shape as value_book /
        # earnings_yield (top of the rank in, below the median out).
        data=("features", "daily_fundamentals"))

    sf.family(
        "earnings_surprise", "event",
        "Standardized earnings surprise (Foster, Olsen & Shevlin 1984); JKP "
        "post-publication +0.35%/month (t 3.43).",
        {"q": [0.8, 0.9], "age": [5, 10], "hold": [40, 60]},
        # Available since 2026-09-26 (sue_features.py -> daily_sue, joined by
        # storage.attach_fundamentals). Bought only within `age` calendar days of the
        # filing, so an old surprise is never bought as news.
        lambda p: sf.G(sf.and_(sf.gt(sf.rank(sf.col("sue")), sf.k(p["q"])),
                               sf.lt(sf.col("sue_age"), sf.k(p["age"] + 0.5))), None, 3.0, p["hold"]),
        data=("features", "daily_fundamentals"))


# Stage Q: holds of one to five sessions (owner, 2026-09-27). Every entry fills at the next open, so a
# one-day hold is the overnight trade. Same-day round trips are not modelled here: the account allows three in
# five sessions, so intraday ideas are recorded in SHADOW by intraday.py.
def _short_term():
    sf.family(
        "st_reversal_1d", "mean_reversion",
        "One-day reversal: the day's biggest losers among liquid names bounce over "
        "the next sessions (Lehmann 1990).",
        {"q": [0.05, 0.1], "hold": [1, 2, 3], "stop": [2.0]},
        lambda p: sf.G(sf.and_(sf.lt(sf.rank(sf.pct(sf.col("close"), 1)), sf.k(p["q"])), LIQ(0.5)),
                       None, p["stop"], p["hold"]))

    sf.family(
        "st_reversal_5d", "mean_reversion",
        "Weekly reversal: last week's biggest losers outperform next week "
        "(Jegadeesh 1990; Lehmann 1990).",
        {"q": [0.05, 0.1], "hold": [2, 3, 5], "stop": [2.5]},
        lambda p: sf.G(sf.and_(sf.lt(sf.rank(sf.pct(sf.col("close"), 5)), sf.k(p["q"])), LIQ(0.5)),
                       None, p["stop"], p["hold"]))

    sf.family(
        "st_momentum_1d", "tactical",
        "One-day momentum: the day's biggest gainers keep going — the opposite bet to "
        "the reversal families, kept as their control.",
        {"q": [0.9, 0.95], "hold": [1, 2], "stop": [2.0]},
        lambda p: sf.G(sf.and_(sf.gt(sf.rank(sf.pct(sf.col("close"), 1)), sf.k(p["q"])), LIQ(0.5)),
                       None, p["stop"], p["hold"]))

    sf.family(
        "st_uptrend_pullback", "mean_reversion",
        "Pullback in an uptrend: a sharp three-day drop in a stock above its 200-day "
        "average is bought for a few sessions.",
        {"q": [0.05, 0.1], "hold": [2, 3, 5], "stop": [2.5]},
        lambda p: sf.G(sf.and_(UPTREND, sf.lt(sf.rank(sf.pct(sf.col("close"), 3)), sf.k(p["q"])), LIQ(0.5)),
                       None, p["stop"], p["hold"]))

    sf.family(
        "st_rsi_oversold", "mean_reversion",
        "RSI oversold above the 200-day: buy RSI(14) below the threshold in an uptrend, "
        "sell when RSI recovers above 50 or at the holding limit.",
        {"rsi": [25, 30], "hold": [3, 5], "stop": [2.5]},
        lambda p: sf.G(sf.and_(UPTREND, sf.lt(sf.col("rsi_14"), sf.k(p["rsi"])), LIQ(0.5)),
                       sf.gt(sf.col("rsi_14"), sf.k(50)), p["stop"], p["hold"]))

    sf.family(
        "st_stoch_oversold", "mean_reversion",
        "Stochastic oversold above the 200-day: %K below the threshold in an uptrend.",
        {"k": [10, 20], "hold": [2, 3], "stop": [2.5]},
        lambda p: sf.G(sf.and_(UPTREND, sf.lt(sf.col("stoch_k"), sf.k(p["k"])), LIQ(0.5)),
                       sf.gt(sf.col("stoch_k"), sf.k(60)), p["stop"], p["hold"]))

    sf.family(
        "st_bollinger_low", "mean_reversion",
        "Below the lower Bollinger band in an uptrend: bought for a few sessions.",
        {"hold": [2, 3, 5], "stop": [2.5]},
        lambda p: sf.G(sf.and_(UPTREND, sf.lt(sf.col("bb_pct"), sf.k(0.0)), LIQ(0.5)),
                       sf.gt(sf.col("bb_pct"), sf.k(0.5)), p["stop"], p["hold"]))

    sf.family(
        "st_volume_shock", "mean_reversion",
        "Volume-shock reversal: a heavy-volume down day among liquid names reverses "
        "(Campbell, Grossman & Wang 1993).",
        {"hold": [1, 2, 3], "stop": [2.5]},
        lambda p: sf.G(sf.and_(sf.gt(sf.rank(sf.col("vol_ratio")), sf.k(0.95)),
                               sf.lt(sf.rank(sf.pct(sf.col("close"), 1)), sf.k(0.1)), LIQ(0.5)),
                       None, p["stop"], p["hold"]))


# Stage S3 and O-ins, O-pol: the composite of weak signals (composite.py), insiders and House members.
def _combined():
    sf.family(
        "multi_signal", "fundamental",
        "Combining weak signals: an IC-weighted, redundancy-corrected composite of "
        "value, earnings yield, FCF/price, profitability, 9-1 momentum, earnings "
        "surprise, the analog score and short volume (Kakushadze & Yu 2016, "
        "'How to Combine a Billion Alphas'). Weights use only ICs whose 20-session "
        "forward return had closed.",
        {"q": [0.9, 0.95], "hold": [20, 60], "stop": [3.0, 4.0]},
        lambda p: sf.G(sf.gt(sf.rank(sf.col("composite")), sf.k(p["q"])), None, p["stop"], p["hold"]),
        data=("features", "daily_fundamentals", "daily_composite"))

    # O-ins (owner, 2026-09-27): insider buying from SEC Form 4, the free EDGAR data.
    sf.family(
        "insider_buying", "fundamental",
        "Insider purchases: open-market buys by officers and directors predict returns, "
        "and 'opportunistic' buyers (not trading in the same month every year) carry "
        "the signal (Cohen, Malloy & Pomorski 2012; Lakonishok & Lee 2001). Usable "
        "from the first session after the filing date.",
        {"buyers": [1, 2], "hold": [20, 60], "stop": [3.0, 4.0]},
        lambda p: sf.G(sf.gt(sf.col("opp_buyers_90"), sf.k(p["buyers"] - 0.5)), None, p["stop"], p["hold"]),
        data=("features", "SEC Form 4 insider transactions"))

    # O-pol (owner, 2026-09-26, low priority): House members' disclosed purchases,
    # usable from the first session after the report was made public.
    sf.family(
        "politician_buying", "event",
        "Congressional trading: stocks bought by members of Congress, from STOCK Act "
        "periodic transaction reports, timed on the public filing date (Ziobrowski et "
        "al. 2004/2011; post-2012 evidence is weak — Belmont et al. 2022). A hypothesis, "
        "tested like any other.",
        {"buyers": [1, 2], "hold": [20, 60], "stop": [3.0]},
        lambda p: sf.G(sf.gt(sf.col("congress_buyers_90"), sf.k(p["buyers"] - 0.5)), None, p["stop"], p["hold"]),
        data=("features", "House periodic transaction reports"))


# Stage P3 and P4: the analog forecaster (analog.py; each score used only analogs whose outcome was already
# known). Synthetic dead companies carry no analog score, so that test reads "not measurable" here.
def _analog():
    sf.family(
        "analog_top", "tactical",
        "Analog forecaster: stocks whose most similar past setups (chart shape and "
        "fundamentals, percentile-matched) rose most often over the next 20 sessions.",
        {"q": [0.9, 0.95], "hold": [10, 20], "stop": [2.5]},
        lambda p: sf.G(sf.gt(sf.rank(sf.col("analog_p_up")), sf.k(p["q"])), None, p["stop"], p["hold"]),
        data=("features", "daily_fundamentals", "analog scores"))

    # P4: the same entry with each trade's stop at its analogs' 10th-percentile outcome
    # (analog_q10): the loss that only one in ten similar past setups suffered.
    def _g(p):
        g = sf.G(sf.gt(sf.rank(sf.col("analog_p_up")), sf.k(p["q"])), None, p["stop"], p["hold"])
        g["risk"]["stop_pct_col"] = "analog_q10"
        return g
    sf.family(
        "analog_stop", "tactical",
        "Analog forecaster with per-trade stops: the stop sits at the 10th-percentile outcome "
        "of the stock's closest past analogs (Stage P4), tightest of that and the ATR stop.",
        {"q": [0.9, 0.95], "hold": [20], "stop": [3.0]}, _g,
        data=("features", "daily_fundamentals", "analog scores"))


def _five_part():
    # docs/AI_CALL_PLAN.md (Stage AR1). Twenty points a part, so a score of 70 or more is four of the five. Fixed before any run.
    import itertools
    parts = (sf.and_(sf.gt(sf.col("price_above_sma50"), sf.k(0.5)), sf.gt(sf.col("golden_cross"), sf.k(0.5))),    # trend
             sf.gt(sf.col("macd_hist"), sf.k(0)),                                                                 # momentum
             sf.gt(sf.col("adx_14"), sf.k(25)),                                                                   # strength
             sf.gt(sf.col("vol_ratio"), sf.k(1.5)),                                                               # volume
             sf.gt(sf.col("stoch_k"), sf.col("stoch_d")))                                                         # shorter time frame

    def _g(p):
        sets = [sf.and_(*c) for c in itertools.combinations(parts, int(p["n"]))]
        entry = sets[0]
        for x in sets[1:]:
            entry = {"op": "or", "args": [entry, x]}
        return sf.G(entry, sf.lt(sf.col("price_above_sma50"), sf.k(0.5)), 2.5, p["hold"])
    sf.family(
        "five_part_score", "momentum",
        "Trend, momentum, strength, volume and the short-term swing agree at the close: the move has several kinds of buyers behind it.",
        {"n": [4, 5], "hold": [10, 20]}, _g)


def _filings():
    # Stage AQ9c: the strategies that need a year-over-year growth rate, a trailing year or a yield (filing_ratios.py), and the
    # volatility families that waited for a volatility in percent (patterns.vol60).
    c, k, gt, lt, and_ = sf.col, sf.k, sf.gt, sf.lt, sf.and_
    rank = lambda name: sf.rank(c(name))                                                    # noqa: E731
    FIL = ("features", "daily_fundamentals", "filing_ratios")
    VOL = ("features", "prices")
    long_hold = {"hold": [40, 60], "stop": [3.0, 5.0]}

    def add(name, why, entry, grid, exit_=None, league="fundamental", data=FIL):
        sf.family(name, league, why, grid, lambda p: sf.G(entry(p), exit_(p) if exit_ else None, p["stop"], p["hold"]), data=data)

    def top(name, why, column, q=(0.8, 0.9), also=None, league="fundamental"):
        """Buy the highest-ranked names on one column, sell when a name falls to the middle."""
        add(name, why, lambda p: and_(gt(rank(column), k(p["q"])), also) if also else gt(rank(column), k(p["q"])),
            {"q": list(q), **long_hold}, lambda p: lt(rank(column), k(0.5)), league)

    add("low_volatility", "Low-volatility anomaly: investors who cannot borrow overpay for risky stocks, so calm ones are cheap (Ang et al. 2006).",
        lambda p: lt(rank("pat_vol60"), k(p["q"])), {"q": [0.2, 0.1], **long_hold}, lambda p: gt(rank("pat_vol60"), k(0.5)), data=VOL)
    add("high_volatility", "The other side of the low-volatility anomaly: the wildest stocks, held briefly.",
        lambda p: gt(rank("pat_vol60"), k(p["q"])), {"q": [0.9], "hold": [5, 10, 20], "stop": [2.0, 3.0]}, league="tactical", data=VOL)
    add("quality_low_volatility", "Profitable and calm: two defensive premia together.",
        lambda p: and_(lt(rank("pat_vol60"), k(1 - p["q"])), gt(rank("roa"), k(p["q"]))), {"q": [0.7, 0.8], **long_hold},
        lambda p: gt(rank("pat_vol60"), k(0.5)), data=("features", "prices", "daily_fundamentals"))
    top("roic", "Return on invested capital: a business that keeps earning a lot on its capital has something others cannot copy.", "fil_roic")
    add("roic_valuation", "Magic Formula: good businesses (return on capital) at low prices (operating income to enterprise value) (Greenblatt 2005).",
        lambda p: and_(gt(rank("fil_roic"), k(p["q"])), gt(rank("fil_ebit_ev"), k(p["q"]))), {"q": [0.6, 0.7], **long_hold})
    top("acquirers_multiple", "Acquirer's multiple: the lowest price for a dollar of operating income, debt included (Carlisle 2014).", "fil_ebit_ev")
    top("sales_to_price", "Price to sales: sales are harder to flatter than earnings (Fisher 1984; O'Shaughnessy 1996).", "fil_sales_yield",
        also=gt(c("fil_margin"), k(0)))
    top("dividend", "High dividend yield from a company that has not cut the dividend.", "fil_div_yield", also=gt(c("fil_div_growth"), k(-0.01)))
    top("dividend_growth", "Dividend growth: a board raises the dividend when it expects to keep paying it.", "fil_div_growth",
        also=gt(c("fil_div_yield"), k(0.005)))
    top("shareholder_yield", "Shareholder yield: dividends and buybacks together (Boudoukh et al. 2007; Faber 2013).", "fil_payout_yield")
    add("net_net", "Graham's net-net: the shares cost less than current assets minus every liability (Graham 1934; Oppenheimer 1986).",
        lambda p: gt(c("fil_ncav_yield"), k(p["ncav"])), {"ncav": [1.0, 1.5], **long_hold}, lambda p: lt(c("fil_ncav_yield"), k(0.75)))
    add("graham_defensive", "Graham's defensive investor: strong balance sheet, growing earnings, a dividend, a modest price (Graham 1949).",
        lambda p: and_(gt(c("fil_current"), k(p["current"])), gt(c("fil_eps_growth"), k(0)), gt(c("fil_div_yield"), k(0)),
                       gt(c("earnings_yield"), k(1 / 15)), gt(c("book_to_market"), k(1 / 1.5))), {"current": [1.5, 2.0], **long_hold})
    add("low_manipulation", "Beneish's M-score: earnings built on receivables and accruals come back; the companies least like past manipulators "
        "do better (Beneish 1999; Beneish, Lee and Nichols 2013).",
        lambda p: and_(lt(rank("fil_mscore"), k(p["q"])), gt(c("earnings_yield"), k(0))), {"q": [0.1, 0.2], **long_hold})
    top("revenue_growth", "Accelerating sales: growth that is faster than in the last report.", "fil_rev_growth", also=gt(c("fil_rev_accel"), k(0)),
        league="momentum")
    add("eps_growth", "Accelerating earnings per share: investors expect growth to fade sooner than it does.",
        lambda p: and_(gt(c("fil_eps_growth"), k(p["g"])), gt(c("fil_eps_accel"), k(0)), gt(c("price_above_sma200"), k(0.5))),
        {"g": [0.25, 0.5], **long_hold}, lambda p: lt(c("fil_eps_growth"), k(0)), "momentum")
    top("margin_expansion", "Rising operating margin: pricing power shows up in margins before it shows up in estimates.", "fil_margin_change",
        also=gt(c("fil_rev_growth"), k(0)))
    add("peg", "Growth at a reasonable price: price/earnings below the earnings growth rate (Lynch 1989).",
        lambda p: and_(lt(c("fil_peg"), k(p["peg"])), gt(c("fil_eps_growth"), k(0.1)), lt(c("fil_eps_growth"), k(1.0)), gt(c("fil_rev_growth"), k(0.05))),
        {"peg": [0.5, 1.0], **long_hold}, lambda p: gt(c("fil_peg"), k(2.0)))
    add("rule_of_40", "Rule of 40: sales growth plus free cash flow margin above 40%, in a rising stock.",
        lambda p: and_(gt(c("fil_rule40"), k(p["r"])), gt(c("fil_rev_growth"), k(0.1)), gt(c("price_above_sma200"), k(0.5))),
        {"r": [0.4, 0.6], **long_hold}, lambda p: lt(c("fil_rule40"), k(0.2)))
    add("canslim", "CANSLIM: fast earnings and sales growth in a market leader near its high, on rising volume (O'Neil 1988).",
        lambda p: and_(gt(c("fil_eps_growth"), k(p["g"])), gt(c("fil_rev_growth"), k(0.2)), gt(rank("pat_ret252"), k(0.8)),
                       gt(c("pct_of_52w_high"), k(0.9)), gt(c("vol_ratio"), k(1.4))),
        {"g": [0.25, 0.5], "hold": [20, 60], "stop": [2.5, 4.0]}, lambda p: lt(c("price_above_sma50"), k(0.5)), "momentum")
    add("growth_momentum", "Fast sales growth and a strong past year: the business and the price agree.",
        lambda p: and_(gt(rank("fil_rev_growth"), k(p["q"])), gt(rank("pat_ret252"), k(p["q"]))),
        {"q": [0.7, 0.8], "hold": [20, 40], "stop": [3.0, 5.0]}, lambda p: lt(c("price_above_sma50"), k(0.5)), "momentum")
    add("filing_growth_drift", "Drift after the report: a fresh filing whose growth in sales and earnings both sped up.",
        lambda p: and_(lt(c("fil_age"), k(6)), gt(c("fil_rev_accel"), k(p["a"])), gt(c("fil_eps_accel"), k(0)), gt(c("fil_eps_growth"), k(0))),
        {"a": [0.0, 0.05], "hold": [20, 40], "stop": [3.0, 5.0]}, league="tactical")


def _anomalies():
    # Stage AQ11: published anomalies the catalogue still listed as not built. Their numbers are helpers in pattern_rules.py, and
    # columns about the industry (industry_cols.py) and special events (event_cols.py).
    c, k, gt, lt, and_ = sf.col, sf.k, sf.gt, sf.lt, sf.and_
    rank = lambda name: sf.rank(c(name))                                                    # noqa: E731
    PX = ("features", "prices")

    def add(name, league, why, entry, grid, exit_=None, data=PX):
        sf.family(name, league, why, grid, lambda p: sf.G(entry(p), exit_, p["stop"], p["hold"]), data=data)

    add("clenow_slope", "momentum", "A steep and even 90-day trend tends to go on; one-day jumps are news, not trend (Clenow, Stocks on the Move, 2015).",
        lambda p: and_(gt(rank("pat_slope90"), k(p["q"])), lt(c("pat_jump90"), k(0.15)), gt(c("close"), c("sma_50"))),
        {"q": [0.8, 0.9], "hold": [20, 40], "stop": [3.0, 5.0]}, lt(rank("pat_slope90"), k(0.5)))
    add("smooth_momentum", "momentum", "Frog in the pan: a rise in many small steps draws less attention than one big jump, so it takes longer to be priced "
        "(Da, Gurun and Warachka 2014).",
        lambda p: and_(gt(rank("pat_ret12_1"), k(p["q"])), lt(rank("pat_steps"), k(0.2))),
        {"q": [0.8, 0.9], "hold": [40, 60], "stop": [3.0, 5.0]}, lt(rank("pat_ret12_1"), k(0.5)))
    add("clear_trend", "momentum", "A rise along a straight line is easy to see and draws buyers for longer than one that zigzags to the same place "
        "(Trended Momentum, Journal of Financial and Quantitative Analysis).",
        lambda p: and_(gt(rank("pat_ret12_1"), k(p["q"])), gt(rank("pat_clarity"), k(0.8))),
        {"q": [0.8, 0.9], "hold": [40, 60], "stop": [3.0, 5.0]}, lt(rank("pat_ret12_1"), k(0.5)))
    IND, EVT = ("features", "prices", "industry_daily"), ("features", "prices", "edgar_forms")
    calm = {"op": "or", "args": [gt(c("ind_mkt24"), k(0)), lt(c("ind_mktvol"), k(0.2))]}
    add("momentum_crash_switch", "momentum", "Momentum crashes come when a wild market turns up after a long fall; the rule stands aside then "
        "(Daniel and Moskowitz 2016).",
        lambda p: and_(gt(rank("pat_ret12_1"), k(p["q"])), calm), {"q": [0.8, 0.9], "hold": [40, 60], "stop": [3.0, 5.0]},
        lt(rank("pat_ret12_1"), k(0.5)), IND)
    add("industry_momentum", "momentum", "News reaches an industry's stocks one after the other, so strong industries stay strong "
        "(Moskowitz and Grinblatt 1999).",
        lambda p: gt(rank("ind_mom6"), k(p["q"])), {"q": [0.85, 0.95], "hold": [20, 60], "stop": [3.0, 5.0]}, lt(rank("ind_mom6"), k(0.5)), IND)
    add("industry_lead_lag", "tactical", "Large stocks move first; the small ones of the same industry follow within days (Lo and MacKinlay 1990; Hou 2007).",
        lambda p: and_(gt(rank("ind_big5"), k(p["q"])), lt(c("dollar_volume_20"), c("ind_dvmed")), lt(c("pat_ret5"), c("ind_big5"))),
        {"q": [0.8, 0.9], "hold": [5, 10], "stop": [3.0]}, None, IND)
    add("value_spread_timing", "fundamental", "Cheap stocks pay most after the gap between cheap and dear has become unusually wide (Asness et al. 2000).",
        lambda p: and_(gt(rank("book_to_market"), k(p["q"])), gt(c("ind_value_gap"), k(0))), {"q": [0.8, 0.9], "hold": [40, 60], "stop": [3.0, 5.0]},
        None, ("features", "daily_fundamentals", "industry_daily"))
    add("split_drift", "tactical", "A company splits its shares when it expects the higher price to last; buyers take months to believe it "
        "(Ikenberry, Rankine and Stice 1996).",
        lambda p: lt(c("evt_split"), k(p["d"])), {"d": [6], "hold": [20, 60], "stop": [3.0, 5.0]}, None, ("features", "splits"))
    add("activist_stake", "tactical", "An investor who reports over 5% and means to press for change tends to get some (Brav, Jiang, Partnoy and Thomas 2008).",
        lambda p: lt(c("evt_13d"), k(p["d"])), {"d": [4], "hold": [20, 60], "stop": [3.0, 5.0]}, None, EVT)
    add("spin_off", "momentum", "Parents' holders sell a spin-off unread, and its own managers then have a reason to do well "
        "(Cusatis, Miles and Woolridge 1993; Greenblatt 1997). Bought once it has 200 days of prices.",
        lambda p: and_(lt(c("evt_spin"), k(p["d"])), gt(c("close"), c("sma_50"))), {"d": [730, 1100], "hold": [60], "stop": [3.0, 5.0]}, None, EVT)
    # Stage AQ15: what companies tell the SEC (event_cols.py, from filing_events).
    TOLD = ("features", "prices", "filing_events")
    clean = and_(gt(c("evt_trouble"), k(365)), and_(gt(c("evt_late"), k(365)), and_(gt(c("evt_sale"), k(90)), gt(c("evt_deal"), k(365)))))
    add("results_expected", "tactical", "Results draw buyers' attention: shares tend to rise into and through the weeks in which a company reports, and "
        "last year's date says when that is (Frazzini and Lamont 2007; Barber et al. 2013).",
        lambda p: and_(lt(c("evt_report_due"), k(p["d"])), gt(c("evt_report_due"), k(1))), {"d": [8, 15], "hold": [10, 20], "stop": [3.0, 5.0]}, None, TOLD)
    add("results_expected_good_record", "tactical", "A company whose last four reports were received well is bought shortly before the next one "
        "(Frazzini and Lamont 2007 joined with Brandt et al. 2008).",
        lambda p: and_(lt(c("evt_report_due"), k(15)), and_(gt(c("evt_report_due"), k(1)), gt(rank("evt_report_move4"), k(p["q"])))),
        {"q": [0.8, 0.9], "hold": [10, 20], "stop": [3.0, 5.0]}, None, TOLD)
    add("results_reaction", "tactical", "The share's own move on its results says how good the news was, and the price goes on in that direction for about a "
        "quarter (Brandt, Kishore, Santa-Clara and Venkatachalam 2008).",
        lambda p: and_(lt(c("evt_report"), k(4)), gt(c("evt_report_move"), k(p["m"]))), {"m": [0.05, 0.1], "hold": [20, 60], "stop": [3.0, 5.0]}, None, TOLD)
    add("results_streak", "momentum", "Four reports in a row that pleased buyers: good news in a company comes in series, and buyers expect it to stop too soon.",
        lambda p: and_(gt(rank("evt_report_move4"), k(p["q"])), gt(c("close"), c("sma_50"))), {"q": [0.9, 0.95], "hold": [40, 60], "stop": [3.0, 5.0]},
        lt(rank("evt_report_move4"), k(0.5)), TOLD)
    add("quiet_company", "fundamental", "Companies that file many 8-K reports earn less afterwards than those that file few: events mean uncertainty being "
        "settled (Zhao 2017).",
        lambda p: and_(lt(rank("evt_news"), k(0.2)), gt(rank("pat_ret12_1"), k(p["q"]))), {"q": [0.5, 0.8], "hold": [40, 60], "stop": [3.0, 5.0]}, None, TOLD)
    add("news_burst", "tactical", "Far more 8-K reports than usual in a quarter while the price rises: something is changing and buyers like it.",
        lambda p: and_(gt(c("evt_news_burst"), k(p["b"])), gt(rank("roc_10"), k(0.8))), {"b": [2.0, 3.0], "hold": [20, 60], "stop": [3.0, 5.0]}, None, TOLD)
    add("self_tender", "tactical", "A company that offers to buy its own shares at a fixed price above today's thinks they are cheap "
        "(Lakonishok and Vermaelen 1990).",
        lambda p: lt(c("evt_tender"), k(p["d"])), {"d": [6, 45], "hold": [20, 60], "stop": [3.0, 5.0]}, None, TOLD)
    add("new_management", "tactical", "An officer or director leaves or arrives at a company whose shares did badly: a change at the top is the usual start "
        "of a turnaround.",
        lambda p: and_(lt(c("evt_officer"), k(6)), and_(lt(rank("pat_ret252"), k(p["q"])), gt(c("close"), c("sma_50")))),
        {"q": [0.2, 0.3], "hold": [20, 60], "stop": [3.0, 5.0]}, None, TOLD)
    add("restructuring", "tactical", "A company reports the cost of closing or cutting part of its business: the bad news is out and the costs fall afterwards.",
        lambda p: lt(c("evt_restructure"), k(p["d"])), {"d": [6, 45], "hold": [20, 60], "stop": [3.0, 5.0]}, None, TOLD)
    add("proxy_contest", "tactical", "Shareholders who fight the board for its seats tend to raise the share's price, whoever wins "
        "(Dodd and Warner 1983; DeAngelo and DeAngelo 1989).",
        lambda p: lt(c("evt_contest"), k(p["d"])), {"d": [6, 45], "hold": [20, 60], "stop": [3.0, 5.0]}, None, TOLD)
    add("pending_takeover", "tactical", "A company whose sale is before its shareholders trades a little below the price agreed until the deal is done; a calm "
        "price says that the buyers' terms are known (Mitchell and Pulvino 2001).",
        lambda p: and_(lt(c("evt_deal"), k(p["d"])), lt(c("pat_vol10"), k(0.006))),
        {"d": [30, 90], "hold": [40, 60], "stop": [5.0, 10.0]}, None, TOLD)
    add("clean_momentum", "momentum", "Last year's winners without a late report, auditor change, delisting notice, write-off, new shares or pending deal on "
        "file: momentum without the companies most likely to break it.",
        lambda p: and_(gt(rank("pat_ret12_1"), k(p["q"])), clean), {"q": [0.8, 0.9], "hold": [40, 60], "stop": [3.0, 5.0]}, lt(rank("pat_ret12_1"), k(0.5)), TOLD)
    add("clean_value", "fundamental", "Cheap companies without a late report, auditor change, delisting notice, write-off, new shares or pending deal on "
        "file: value without the companies that are cheap for a reason.",
        lambda p: and_(gt(rank("book_to_market"), k(p["q"])), clean), {"q": [0.8, 0.9], "hold": [40, 60], "stop": [3.0, 5.0]}, None,
        (*TOLD, "daily_fundamentals"))
    add("overnight_winners", "tactical", "The buyers who trade at the open come back: stocks that gained overnight for a month keep doing so "
        "(Lou, Polk and Skouras 2019).",
        lambda p: gt(rank("pat_overnight21"), k(p["q"])), {"q": [0.9, 0.95], "hold": [10, 20], "stop": [3.0]})


def _share_volume():
    # Stage AQ9d: what trading volume says about a stock, now that volume_cols.py knows shares traded and shares outstanding.
    c, k, gt, lt, and_ = sf.col, sf.k, sf.gt, sf.lt, sf.and_
    rank = lambda name: sf.rank(c(name))                                                    # noqa: E731
    PX, TURN = ("features", "prices", "splits"), ("features", "prices", "splits", "fundamentals")
    hold = {"hold": [40, 60], "stop": [3.0, 5.0]}

    def add(name, league, why, entry, grid, exit_=None, data=PX):
        sf.family(name, league, why, grid, lambda p: sf.G(entry(p), exit_, p["stop"], p["hold"]), data=data)

    add("low_turnover", "tactical", "Stocks few people trade must pay their owners for being hard to sell (Datar, Naik and Radcliffe 1998; "
        "Jensen, Kelly and Pedersen's turnover_126d).",
        lambda p: lt(rank(f"shr_turn{p['n']}"), k(p["q"])), {"q": [0.1, 0.2], "n": [126, 252], **hold}, None, TURN)
    add("even_turnover", "tactical", "Stocks whose trading swings from quiet to wild earn less afterwards; this buys the evenly traded ones "
        "(Chordia, Subrahmanyam and Anshuman 2001).",
        lambda p: lt(rank("shr_turnvar"), k(p["q"])), {"q": [0.1, 0.2], **hold})
    add("early_momentum", "momentum", "Winners that few people trade yet are early in their rise; heavily traded winners are late "
        "(Lee and Swaminathan 2000).",
        lambda p: and_(gt(rank("pat_ret12_1"), k(p["q"])), lt(rank("shr_turn252"), k(p["v"]))), {"q": [0.7, 0.8], "v": [0.3, 0.5], **hold},
        lt(rank("pat_ret12_1"), k(0.5)), TURN)
    add("busy_winners", "momentum", "Last year's winners among the half of all stocks with the most shares traded: the rise is confirmed by many buyers.",
        lambda p: and_(gt(rank("pat_ret252"), k(p["q"])), gt(rank("shr_volume"), k(0.5))),
        {"q": [0.8, 0.9], "hold": [20, 40], "stop": [3.0, 5.0]})
    add("busiest_day", "tactical", "A day with far more trading than usual puts a stock in front of new buyers, who keep coming for weeks "
        "(Gervais, Kaniel and Mingelgrin 2001).",
        lambda p: and_(gt(c("shr_high50"), k(p["h"])), gt(c("close"), c("sma_50"))), {"h": [0.9, 0.97], "hold": [20, 40], "stop": [3.0, 5.0]})
    add("dried_up_volume", "tactical", "Trading that has dried up against the stock's own year means the sellers are done.",
        lambda p: and_(lt(rank("shr_turnchg"), k(p["q"])), gt(c("price_above_sma200"), k(0.5))), {"q": [0.05, 0.1], "hold": [20, 60], "stop": [3.0]})


def _big_runs():
    # Stage AQ12: the stocks a model gives the best odds of a 20% rise in 20 sessions against a 20% fall (run_model.py).
    # Wide stops and no profit target: a big run is held to the time limit.
    c, k, gt, and_ = sf.col, sf.k, sf.gt, sf.and_
    grid = {"q": [0.98, 0.995], "hold": [20, 60], "stop": [5.0, 10.0]}

    def add(name, why, entry):
        sf.family(name, "momentum", why, grid, lambda p: sf.G(entry(p), None, p["stop"], p["hold"]), data=("features", "prices", "run_model"))
    add("big_run", "Big rises and big falls come from the same wild stocks, so this buys where the odds of a rise beat the odds of a fall by most.",
        lambda p: gt(sf.rank(c("run_edge")), k(p["q"])))
    add("big_run_trend", "The same, only in stocks already above their 200-day average: a run that has begun and has the odds behind it.",
        lambda p: and_(gt(sf.rank(c("run_edge")), k(p["q"])), gt(c("price_above_sma200"), k(0.5))))
    add("big_run_likely", "The same, only where a big rise is also common: among the tenth of stocks with the best odds of one.",
        lambda p: and_(gt(sf.rank(c("run_edge")), k(p["q"] - 0.03)), gt(sf.rank(c("run_up")), k(0.9))))


def _deep_learning():
    # Stage AQ11: neural networks that read a stock's own past returns and nothing else (deep_model.py).
    c, k, gt, and_ = sf.col, sf.k, sf.gt, sf.and_

    def add(name, league, why, grid, entry):
        sf.family(name, league, why, grid, lambda p: sf.G(entry(p), None, p["stop"], p["hold"]), data=("features", "prices", "deep_model"))
    add("deep_week", "momentum", "A deep network sorted stocks by their past returns and its best picks beat the rest within days (Krauss, Do and Huck 2017).",
        {"q": [0.95, 0.99], "hold": [5, 10], "stop": [3.0, 5.0]}, lambda p: gt(sf.rank(c("dnn_week")), k(p["q"])))
    add("deep_month", "momentum", "The same network asked about the next month instead of the next week.",
        {"q": [0.95, 0.99], "hold": [20, 40], "stop": [3.0, 5.0]}, lambda p: gt(sf.rank(c("dnn_month")), k(p["q"])))
    add("deep_trend", "momentum", "The month's best picks, only in stocks already above their 200-day average.",
        {"q": [0.95, 0.99], "hold": [20], "stop": [3.0, 5.0]},
        lambda p: and_(gt(sf.rank(c("dnn_month")), k(p["q"])), gt(c("price_above_sma200"), k(0.5))))
    add("deep_and_trees", "momentum", "Two kinds of model that read different things agree: the network on past returns and the trees on the odds of a big run.",
        {"q": [0.9], "hold": [20, 60], "stop": [5.0, 10.0]},
        lambda p: and_(gt(sf.rank(c("dnn_month")), k(p["q"])), gt(sf.rank(c("run_edge")), k(p["q"]))))


def _dividends():
    # Stage AQ11: the days around an ex-day (dividend_cols.py). The next one is expected from the past ones, not read from an announcement.
    c, k, gt, lt, and_ = sf.col, sf.k, sf.gt, sf.lt, sf.and_

    def add(name, league, why, entry, grid, exit=None):
        sf.family(name, league, why, grid, lambda p: sf.G(entry(p), exit and exit(p), p["stop"], p["hold"]), data=("features", "prices", "dividends"))
    add("before_ex_day", "tactical", "Buyers who want the dividend bid the stock up in the weeks before its ex-day (Hartzmark and Solomon 2013). Sold as it arrives.",
        lambda p: and_(lt(c("div_next"), k(p["d"])), and_(gt(c("div_next"), k(p["d"] - 8)), gt(c("div_yield"), k(p["y"])))),
        {"d": [15, 30], "y": [0.0, 0.0075], "hold": [10, 20], "stop": [3.0]}, lambda p: lt(c("div_since"), k(2)))
    add("dividend_capture", "tactical", "Bought days before the ex-day and sold after it: the price falls by less than the dividend (Elton and Gruber 1970).",
        lambda p: and_(lt(c("div_next"), k(4)), and_(gt(c("div_next"), k(0)), gt(c("div_yield"), k(p["y"])))),
        {"y": [0.005, 0.0125], "hold": [5, 10], "stop": [3.0, 5.0]})
    add("after_ex_day", "mean_reversion", "Holders who only wanted the dividend sell on its ex-day, and the price recovers in the weeks after.",
        lambda p: and_(lt(c("div_since"), k(3)), gt(c("div_yield"), k(p["y"]))), {"y": [0.0, 0.0075, 0.0125], "hold": [10, 20], "stop": [3.0]})
    add("dividend_raise", "momentum", "A raise says what managers expect, and prices take months to follow (Michaely, Thaler and Womack 1995).",
        lambda p: and_(lt(c("div_since"), k(5)), gt(c("div_growth"), k(p["g"]))), {"g": [0.1, 0.25], "hold": [20, 60], "stop": [3.0, 5.0]})
    add("first_dividend", "momentum", "Stocks that start to pay keep rising for up to a year (Michaely, Thaler and Womack 1995).",
        lambda p: lt(c("div_first"), k(p["d"])), {"d": [5, 60], "hold": [60], "stop": [3.0, 5.0]})
    add("dividend_growers", "value", "Companies that raise their dividend every year are the steady ones; bought in a rising trend or on a dip in it.",
        lambda p: and_(gt(c("div_raises"), k(p["n"])), and_(gt(c("price_above_sma200"), k(0.5)), lt(c("rsi_14"), k(p["rsi"])))),
        {"n": [4, 9], "rsi": [40, 100], "hold": [20, 60], "stop": [5.0]})


def _famous_investors():
    # Stage AQ11: 13F filings of a fixed list of managers (guru_cols.py), read from the day after each was filed.
    c, k, gt, lt, and_ = sf.col, sf.k, sf.gt, sf.lt, sf.and_

    def add(name, league, why, entry, grid):
        sf.family(name, league, why, {**grid, "hold": [20, 60], "stop": [5.0]}, lambda p: sf.G(entry(p), None, p["stop"], p["hold"]),
                  data=("features", "prices", "13F filings"))
    add("guru_best_ideas", "value", "A good manager's largest holdings do better than the rest of the book (Cohen, Polk and Silli 2010).",
        lambda p: gt(c("guru_top"), k(p["w"])), {"w": [0.08, 0.15]})
    add("guru_new_buy", "value", "Copying famous investors' purchases after they are filed (Martin and Puthenpurackal 2008, on Berkshire Hathaway).",
        lambda p: and_(lt(c("guru_new"), k(p["d"])), gt(c("guru_top"), k(p["w"]))), {"d": [5, 30], "w": [0.0, 0.03]})
    add("guru_consensus", "value", "Several famous investors own it at once.", lambda p: gt(c("guru_holders"), k(p["n"])), {"n": [3, 5]})
    add("guru_on_sale", "mean_reversion", "A large holding of a famous investor, bought on a deep dip: the price is below what the filing showed.",
        lambda p: and_(gt(c("guru_top"), k(p["w"])), lt(c("rsi_14"), k(p["rsi"]))), {"w": [0.03, 0.08], "rsi": [30, 40]})
    add("guru_trend", "momentum", "Owned by several famous investors and already rising.",
        lambda p: and_(gt(c("guru_holders"), k(p["n"])), gt(sf.rank(c("pct_of_52w_high")), k(p["q"]))), {"n": [1, 3], "q": [0.5, 0.8]})


def _large_investors():
    # Stage AQ11: the SEC's data sets of every 13F filer (inst_cols.py). The best are chosen each quarter by their record up to then,
    # so nobody is on the list because of what came later.
    c, k, gt, lt, and_ = sf.col, sf.k, sf.gt, sf.lt, sf.and_

    def add(name, league, why, entry, grid):
        sf.family(name, league, why, {**grid, "hold": [20, 60], "stop": [5.0]}, lambda p: sf.G(entry(p), None, p["stop"], p["hold"]),
                  data=("features", "prices", "13F data sets"))
    add("best_record_holds", "value", "Held by several of the 50 managers with the best record so far (Wermers, Yao and Zhao 2012 forecast stocks from holdings).",
        lambda p: gt(c("inst_best"), k(p["n"])), {"n": [1, 4]})
    add("best_record_buys", "value", "Bought new last quarter by managers with the best record so far.",
        lambda p: gt(c("inst_best_new"), k(p["n"])), {"n": [0, 1]})
    add("best_record_on_sale", "mean_reversion", "Held by several managers with the best record so far, bought on a deep dip.",
        lambda p: and_(gt(c("inst_best"), k(1)), lt(c("rsi_14"), k(p["rsi"]))), {"rsi": [30, 40]})
    add("best_record_trend", "momentum", "Held by several managers with the best record so far and near its high.",
        lambda p: and_(gt(c("inst_best"), k(p["n"])), gt(sf.rank(c("pct_of_52w_high")), k(0.8))), {"n": [1, 4]})
    add("quality_of_holders", "value", "A manager is as good as the company they keep, and a stock as good as its holders (after Cohen, Coval and Pastor 2005).",
        lambda p: gt(sf.rank(c("inst_quality")), k(p["q"])), {"q": [0.8, 0.95]})
    add("breadth_rising", "momentum", "More managers hold it than a quarter ago (Chen, Hong and Stein 2002; Nagel 2005 found nothing on average).",
        lambda p: gt(sf.rank(c("inst_breadth")), k(p["q"])), {"q": [0.8, 0.95]})
    add("breadth_and_trend", "momentum", "More managers hold it than a quarter ago, and it is near its high.",
        lambda p: and_(gt(sf.rank(c("inst_breadth")), k(p["q"])), gt(sf.rank(c("pct_of_52w_high")), k(0.8))), {"q": [0.8, 0.95]})
    add("neglected", "value", "Stocks few institutions hold (Arbel, Carvell and Strebel 1983; a later study says the effect is that of small size).",
        lambda p: lt(sf.rank(c("inst_holders")), k(p["q"])), {"q": [0.1, 0.25]})


def _report_wording():
    # Stage AQ11: how much a company rewrote its annual report (wording_cols.py). The published effect is mostly a fall after changes,
    # which needs a short sale; the rules below buy the companies that changed nothing.
    c, k, gt, lt, and_ = sf.col, sf.k, sf.gt, sf.lt, sf.and_

    def add(name, league, why, entry, grid):
        sf.family(name, league, why, {**grid, "hold": [20, 60], "stop": [5.0]},
                  lambda p: sf.G(and_(lt(c("txt_since"), k(90)), entry(p)), None, p["stop"], p["hold"]), data=("features", "prices", "10-K text"))
    add("lazy_prices", "value", "A company that repeats last year's report word for word has nothing new to hide (Cohen, Malloy and Nguyen 2020).",
        lambda p: gt(sf.rank(c("txt_same")), k(p["q"])), {"q": [0.8, 0.95]})
    add("unchanged_risks", "value", "The same for the risk factors alone, where the published effect was largest.",
        lambda p: gt(sf.rank(c("txt_risk_same")), k(p["q"])), {"q": [0.8, 0.95]})
    add("unchanged_and_rising", "momentum", "An unchanged report from a company whose stock is already near its high.",
        lambda p: and_(gt(sf.rank(c("txt_same")), k(p["q"])), gt(sf.rank(c("pct_of_52w_high")), k(0.7))), {"q": [0.7, 0.9]})
    add("short_report", "value", "Short annual reports are understood at once; long ones hide bad news (You and Zhang 2009; Loughran and McDonald 2014).",
        lambda p: and_(lt(sf.rank(c("txt_words")), k(p["q"])), lt(c("txt_growth"), k(0.1))), {"q": [0.1, 0.25]})


def _patterns():
    # Stage AQ9b: every chart and candlestick pattern, trader setup and classic indicator in pattern_rules.py is a family.
    import patterns
    for name, d in patterns.P.items():
        sf.family(patterns.PREFIX + name, d["league"], f"{d['why']} ({d['source']})", {"hold": d["hold"], "stop": [d["stop"]]},
                  lambda p, name=name: patterns.genome(name, p["hold"]), data=("features", "prices"))


def link_library(conn):
    """Stamp strategy_library rows with the family that implements them.

    Only rows that already exist are touched; a missing entry is skipped, never
    created, so this cannot invent library coverage.
    """
    updated = 0
    for name, entry_ids in PUBLISHED.items():
        for entry_id in entry_ids:
            cur = conn.execute(
                "UPDATE strategy_library SET implementation=? WHERE entry_id=?",
                ("factory family " + name, entry_id))
            updated += cur.rowcount
    conn.commit()
    return updated


for _add in (_knowledge, _published, _short_term, _combined, _analog, _five_part, _filings, _anomalies, _share_volume, _big_runs, _deep_learning, _dividends, _famous_investors,
             _large_investors, _report_wording, _patterns):
    _add()
