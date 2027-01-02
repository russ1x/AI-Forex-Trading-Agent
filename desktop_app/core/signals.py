"""Simple, explainable indicator calculations; no predictive model is implied."""
from math import isfinite

def ema(values, period):
    if len(values)<period: return None
    alpha=2/(period+1); result=sum(values[:period])/period
    for value in values[period:]: result=alpha*value+(1-alpha)*result
    return result

def rsi(values, period=14):
    if len(values)<period+1: return None
    changes=[values[i]-values[i-1] for i in range(1,len(values))]
    gains=[max(x,0) for x in changes[-period:]]; losses=[max(-x,0) for x in changes[-period:]]
    avg_gain=sum(gains)/period; avg_loss=sum(losses)/period
    if avg_loss==0: return 100.0
    return 100-100/(1+avg_gain/avg_loss)

def analyze_closes(closes):
    values=[float(x) for x in closes]
    if len(values)<50 or not all(isfinite(x) and x>0 for x in values):
        return {"direction":"WAIT","score":0,"reasons":["At least 50 valid positive closing prices are required."],"price":values[-1] if values else None}
    fast=ema(values,20); slow=ema(values,50); momentum=rsi(values)
    points=0; reasons=[]
    if fast>slow: points+=1; reasons.append("EMA 20 is above EMA 50")
    elif fast<slow: points-=1; reasons.append("EMA 20 is below EMA 50")
    if values[-1]>fast: points+=1; reasons.append("Price is above EMA 20")
    else: points-=1; reasons.append("Price is below EMA 20")
    if momentum is not None and momentum>=55: points+=1; reasons.append(f"RSI is supportive at {momentum:.1f}")
    elif momentum is not None and momentum<=45: points-=1; reasons.append(f"RSI is weak at {momentum:.1f}")
    direction="BUY" if points>=2 else "SELL" if points<=-2 else "WAIT"
    return {"direction":direction,"score":round(abs(points)/3*100),"price":values[-1],"ema20":fast,"ema50":slow,"rsi":momentum,"reasons":reasons,
            "disclaimer":"Rule-based research signal, not a probability or a recommendation."}
