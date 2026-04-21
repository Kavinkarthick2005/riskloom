from __future__ import annotations
import logging
from typing import TYPE_CHECKING, Dict, Any

from app.core.config import settings
from ai.prompts import build_risk_prompt

if TYPE_CHECKING:
    from analytics.risk_engine import RiskResult

logger = logging.getLogger(__name__)

class AIExplainer:
  def explain(self, portfolio_name: str, holdings_count: int, risk_result: RiskResult, tech_results: list) -> dict:
    """
    Generates a plain-language narrative explaining the portfolio risk using Groq AI.
    """
    try:
        from groq import Groq
    except ImportError:
        logger.error("groq package not installed")
        return {"summary": "AI narrative engine not configured.", "recommendations": [], "full_text": ""}
        
    client = Groq(api_key=settings.GROQ_API_KEY)
    prompt = build_risk_prompt(portfolio_name, holdings_count, risk_result, tech_results)
    
    try:
      response = client.chat.completions.create(
        model="llama-3.1-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=600,
        temperature=0.4
      )
      text = response.choices[0].message.content
      
      # Parse the response
      summary = ""
      recommendations = []
      
      if "SUMMARY:" in text:
        # Split by SUMMARY: and then by RECOMMENDATIONS: to get the text in between
        summary_part = text.split("SUMMARY:")[1]
        summary = summary_part.split("RECOMMENDATIONS:")[0].strip()
      
      if "RECOMMENDATIONS:" in text:
        rec_block = text.split("RECOMMENDATIONS:")[1].strip()
        for line in rec_block.split("\n"):
          line = line.strip()
          # Handle bullet points or numbered lists
          if line and (line[0].isdigit() or line.startswith("-") or line.startswith("*")):
            # Remove the prefix (e.g., "1. " or "- ")
            content = line
            if line[0].isdigit() and len(line) > 2:
                # Find the first space or dot then space
                idx = line.find(' ')
                if idx != -1:
                    content = line[idx+1:].strip()
            elif (line.startswith("-") or line.startswith("*")) and len(line) > 1:
                content = line[1:].strip()
            
            if content:
                recommendations.append(content)
      
      return {
          "summary": summary, 
          "recommendations": recommendations[:3], 
          "full_text": text
      }
    
    except Exception as e:
      logger.error(f"Groq AI error: {str(e)}")
      return {
          "summary": "AI narrative unavailable for this report.", 
          "recommendations": [], 
          "full_text": ""
      }
