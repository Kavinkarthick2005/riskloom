from __future__ import annotations
from typing import TYPE_CHECKING, List

if TYPE_CHECKING:
    from analytics.risk_engine import RiskResult
    from analytics.technical import TechResult

def build_risk_prompt(portfolio_name: str, holdings_count: int, risk_result: RiskResult, tech_results: List[TechResult]) -> str:
  
  tech_summary = ""
  for t in tech_results:
    tech_summary += f"  {t.symbol}: RSI={t.rsi:.1f} ({t.rsi_signal}), EMA={t.ema_signal}, MACD={t.macd_signal}\n"
  
  return f"""You are a friendly financial risk analyst explaining a portfolio report to a retail investor.

Portfolio: {portfolio_name}
Total Holdings: {holdings_count} stocks
Overall Risk Score: {risk_result.risk_score:.1f}/100 ({risk_result.risk_level})
Annualized Volatility: {risk_result.volatility*100:.1f}%
1-Day Value at Risk (95%): ${abs(risk_result.var_95):,.2f}
Sharpe Ratio: {risk_result.sharpe_ratio:.2f}
Portfolio Beta: {risk_result.beta:.2f}
Maximum Historical Drawdown: {abs(risk_result.max_drawdown)*100:.1f}%
Diversification Index: {risk_result.diversification_index:.2f}/1.00

Technical signals:
{tech_summary}

Write a 4-5 sentence plain-language explanation avoiding jargon. Then write exactly 3 specific actionable recommendations.

Respond in EXACTLY this format:
SUMMARY: [explanation here]
RECOMMENDATIONS:
1. [recommendation]
2. [recommendation]
3. [recommendation]"""
