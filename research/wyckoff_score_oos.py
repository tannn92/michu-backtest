"""PRE-REGISTERED OOS for Wyckoff Footprint-Scoring (BTC 1d) — PRESS-PLAY next session.
Runs ONLY after: (1) Core runner effort-seed wiring lands (ctx.features() populated from EffortStore),
(2) Data backfill data_store/effort/BTCUSDT/1d reaches >=2023. Verify both before trusting numbers.
Pre-reg: research/wyckoff-footprint-prereg.md (weights/gate/thr FROZEN + QA countersigned).

SYMBOL NOTE: OHLCV source='binance' symbol='BTC'; effort store keyed 'BTCUSDT' — runner wiring maps them.
Verdict on 1d. thr swept {50..70} (PASS = OOS plateau, not spike). trail_k tuned on TRAIN {2,3,4} only.
Robustness (equal-weight + perturb +-20%) uses the landed weight-override hook (a2b9e5e: strategy spring_weights/
sos_weights). Also reports: Spring-only vs SOS/LPS-only separately (QA result-gate), and TRAIN trade-count split
pre/post-2021-01 (2020 bars have OI=NaN → OI terms renorm out; pre-reg §1 disclosure).
"""
import datetime as dt, json
from hlbot.backtest.runner import assemble_from_config, run_backtest
from hlbot.data.store import ParquetStore
B = "reports/"  # repo-relative output
def ms(d): return int(dt.datetime.strptime(d,"%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp()*1000)
TRAIN=("2020-01-01","2022-12-31"); TEST=("2023-01-01","2026-06-30"); LOCKBOX=("2026-01-01","2026-06-30")

# Frozen weight vectors (pre-reg §3; keys per hlbot/strategies/wyckoff_score.py SPRING_W/SOS_W)
SPRING_W={"t1":20.0,"t2":30.0,"t3":20.0,"t4":20.0,"t5":10.0}
SOS_W={"s1":40.0,"s2":30.0,"s3":30.0}

def cfg(thr, k, spring_w=None, sos_w=None):
    p=dict(struct_window=60, bins=40, atr_len=14, probe=5, t2_lookback=10, pullback_max_bars=6, vol_ma_len=20,
           sos_range_mult=1.2, sos_vol_mult=1.5, pullback_vol_mult=0.8, t2_test_atr=0.6,
           spring_thr=thr, sos_thr=thr, sl_buffer_atr=0.5, trail_atr_k=k, maker_entry=False,
           cvd_sigma_win=20, funding_decile_win=90, divergence_lookback=10)
    if spring_w is not None: p["spring_weights"]=spring_w
    if sos_w is not None: p["sos_weights"]=sos_w
    return {"universe":["BTC"], "timeframe":"1d",
            "data":{"binance":{"base_url":"x","symbols":{}},"hyperliquid":{"info_url":"x","ws_url":"x"},
                    "store":{"backend":"parquet","path":"data_store/"}},
            "strategy":{"name":"wyckoff_score","params":p},
            "risk":{"max_leverage":5,"risk_per_trade_pct":0.2,"max_concurrent_positions":1,"stop_loss_pct":1.0,"take_profit_pct":2.0},
            "execution":{"mode":"paper","limit_good_bars":1,"fees":{"taker_bps":4.5,"maker_bps":1.5},"slippage_bps":2.0,"funding":{"enabled":False}},
            "guardian":{"session_risk_budget_usd":200},"backtest":{"starting_equity":10000.0}}

def metrics(o):
    m=o.metrics; pnls=list(o.result.trade_pnls); w=[x for x in pnls if x>0]; l=[x for x in pnls if x<0]
    dd=abs(getattr(m,"max_drawdown",0.0)) or 1e-9; top3=sum(sorted(pnls,reverse=True)[:3]); tot=sum(pnls) or 1e-9
    aw=sum(w)/len(w) if w else 0.0; al=abs(sum(l)/len(l)) if l else 0.0
    return {"trades":m.num_trades,"ret":m.total_return,"maxDD":getattr(m,"max_drawdown",0.0),"MAR":m.total_return/dd,
            "pf":m.profit_factor,"win":getattr(m,"win_rate",float("nan")),"payoff":(aw/al if al else float("inf")),
            "expectancy":(sum(pnls)/len(pnls) if pnls else 0.0),"pct_top3":(top3/tot if pnls else 0.0)}

def run_cell(thr,k,start,end,spring_w=None,sos_w=None):
    a=assemble_from_config(cfg(thr,k,spring_w,sos_w),start=ms(start),end=ms(end),source="binance")
    o=run_backtest(feed=a.feed,strategy=a.strategy,risk=a.risk,guardian=a.guardian,config=a.config,portfolio=a.is_portfolio)
    return metrics(o)

def run_side(side, thr, k, start, end):
    """Isolate one setup: disable the other side by setting its threshold unreachable (1e9)."""
    c=cfg(thr,k); c["strategy"]["params"]["sos_thr" if side=="spring" else "spring_thr"]=1e9
    a=assemble_from_config(c,start=ms(start),end=ms(end),source="binance")
    o=run_backtest(feed=a.feed,strategy=a.strategy,risk=a.risk,guardian=a.guardian,config=a.config,portfolio=a.is_portfolio)
    return metrics(o)

def bh(start,end):
    df=ParquetStore("data_store").read("binance","BTC","1d",ms(start),ms(end)); c=df["close"].reset_index(drop=True)
    ret=c.iloc[-1]/c.iloc[0]-1.0; roll=c.cummax(); dd=((c-roll)/roll).min()
    return {"ret":float(ret),"maxDD":float(dd),"MAR":float(ret/abs(dd)) if dd else float("inf")}

if __name__=="__main__":
    # 1) TRAIN: tune trail_k in {2,3,4} at thr=60 by MAR (walk-forward hyperparam)
    print(f"TRAIN {TRAIN} tune trail_k@thr60:",flush=True)
    tr={k:run_cell(60,k,*TRAIN) for k in (2.0,3.0,4.0)}
    for k,r in tr.items(): print(f"  k{k}: trades={r['trades']} ret={r['ret']:+.3f} MAR={r['MAR']:.2f} pf={r['pf']:.3f}",flush=True)
    bestk=max(tr, key=lambda k: tr[k]["MAR"]); print(f"  -> TRAIN best trail_k={bestk} (frozen)",flush=True)
    # 2) OOS TEST: sweep thr {50..70} at frozen trail_k (report full curve; PASS=plateau not spike). Verdict @ thr=60.
    print(f"=== OOS {TEST} (frozen trail_k={bestk}), thr sensitivity ===",flush=True)
    curve={}
    for thr in (50,55,60,65,70):
        r=run_cell(thr,bestk,*TEST); curve[thr]=r
        print(f"  thr{thr}: trades={r['trades']} ret={r['ret']:+.3f} maxDD={r['maxDD']:+.3f} MAR={r['MAR']:.2f} pf={r['pf']:.3f} win={r['win']:.3f} payoff={r.get('payoff',0):.2f} exp={r.get('expectancy',0):+.2f}",flush=True)
    v=curve[60]; bt=bh(*TEST)
    print(f"VERDICT@thr60: trades={v['trades']} ret={v['ret']:+.3f} MAR={v['MAR']:.2f}",flush=True)
    print(f"B&H BTC {TEST}: ret={bt['ret']:+.3f} MAR={bt['MAR']:.2f}",flush=True)
    print(f"  => {'BEATS' if v['ret']>bt['ret'] else 'LOSES'} return | {'BEATS' if v['MAR']>bt['MAR'] else 'LOSES'} MAR",flush=True)
    # 2b) Spring vs SOS/LPS SEPARATELY (QA result-gate) @ frozen thr=60/bestk
    sides={s:run_side(s,60,bestk,*TEST) for s in ("spring","sos")}
    for s,r in sides.items():
        print(f"  [{'Spring' if s=='spring' else 'SOS/LPS'} only] trades={r['trades']} ret={r['ret']:+.3f} MAR={r['MAR']:.2f} pf={r['pf']:.3f} payoff={r.get('payoff',0):.2f}",flush=True)
    # 2c) TRAIN trade-count split pre/post-2021-01 (QA §1 disclosure: 2020 bars OI=NaN → OI terms renorm out)
    tr2020=run_cell(60,bestk,"2020-01-01","2020-12-31"); tr2122=run_cell(60,bestk,"2021-01-01","2022-12-31")
    print(f"  TRAIN split @thr60: 2020(OI-less) trades={tr2020['trades']} | 2021-22(full-OI) trades={tr2122['trades']}",flush=True)
    # 3) ROBUSTNESS (pre-reg §5, PRE-COMMITTED — part of the single analysis, NOT iteration): equal-weight + perturb.
    print(f"=== ROBUSTNESS (frozen thr=60, trail_k={bestk}) — edge must survive ===",flush=True)
    eqs={k2:20.0 for k2 in SPRING_W}; eqo={k2:100.0/3 for k2 in SOS_W}
    rob={}
    rob["equal_weight"]=run_cell(60,bestk,*TEST,spring_w=eqs,sos_w=eqo)
    print(f"  equal-weight: trades={rob['equal_weight']['trades']} ret={rob['equal_weight']['ret']:+.3f} MAR={rob['equal_weight']['MAR']:.2f}",flush=True)
    for name,base in (("spring",SPRING_W),("sos",SOS_W)):
        for term in base:
            for f in (1.2,0.8):
                w=dict(base); w[term]=base[term]*f
                sw = w if name=="spring" else None; so = w if name=="sos" else None
                r=run_cell(60,bestk,*TEST,spring_w=sw,sos_w=so)
                rob[f"{name}.{term}x{f}"]=r
                print(f"  {name}.{term}×{f}: trades={r['trades']} ret={r['ret']:+.3f} MAR={r['MAR']:.2f}",flush=True)
    mars=[x["MAR"] for x in rob.values()]
    print(f"  ROBUSTNESS MAR spread: min={min(mars):.2f} max={max(mars):.2f} (frozen={v['MAR']:.2f}) — edge robust if all stay same sign & clear B&H direction",flush=True)
    json.dump({"train":tr,"bestk":bestk,"oos_curve":curve,"bh":bt,"sides":sides,
               "train_split":{"y2020_oi_less":tr2020,"y2021_22_full_oi":tr2122},"robustness":rob},
              open(B+"wyckoff_score_oos.json","w"),indent=2,default=str)
    print("saved. touch-count TEST = 1 pre-registered analysis (verdict@thr60 + sensitivity + robustness, all pre-committed §4/§5).",flush=True)
