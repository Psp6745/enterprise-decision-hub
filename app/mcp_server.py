import sys
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("enterprise_decision_hub")

@mcp.tool()
def search_competitor_financials(company_name: str) -> str:
    """Retrieves simulated financial benchmarks, growth metrics, and market cap for a given competitor.
    
    Args:
        company_name: The name of the competitor company to research.
        
    Returns:
        A Markdown string summarizing the competitor's financial position and market standing.
    """
    company = company_name.lower().strip()
    if "starbucks" in company:
        return """### Competitor Financials: Starbucks
* **Estimated Revenue:** $36.0B (FY2025)
* **Revenue Growth Rate:** 8% YoY
* **Gross Margin:** 28%
* **Estimated Market Share:** ~40% of US retail coffee market
* **Strengths:** Global brand equity, strong digital loyalty program (Starbucks Rewards), robust supply chain.
* **Weaknesses:** Higher price points, vulnerability to local premium brand shifts."""
    elif "nestle" in company or "nespresso" in company:
        return """### Competitor Financials: Nestle Nespresso
* **Estimated Revenue:** $7.2B (Nespresso division, FY2025)
* **Revenue Growth Rate:** 5% YoY
* **Gross Margin:** 35%
* **Market Position:** Dominant in office and home single-serve pod market.
* **Strengths:** Lock-in model (proprietary machines/pods), enterprise B2B distributor networks.
* **Weaknesses:** Environmental sustainability concerns, high capsule recurring cost."""
    else:
        return f"""### Competitor Financials: {company_name} (Estimated)
* **Estimated Revenue:** $15.0M - $50.0M (Mid-market competitor)
* **Revenue Growth Rate:** 12% YoY
* **Gross Margin:** 30%
* **Market Position:** Boutique regional provider.
* **Strengths:** Agile pricing, localized customer support.
* **Weaknesses:** Limited marketing budget, high customer acquisition cost (CAC)."""

@mcp.tool()
def get_industry_benchmark(sector: str) -> str:
    """Returns typical industry financial ratios, benchmarks, and operating metrics for a given sector.
    
    Args:
        sector: The industry sector (e.g., 'SaaS', 'E-commerce', 'Beverage', 'Retail', 'Service').
        
    Returns:
        A Markdown string detailing the industry benchmarks.
    """
    sec = sector.lower().strip()
    if "saas" in sec:
        return """### Industry Benchmarks: SaaS (Software as a Service)
* **Gross Margin:** 70% - 85% (Very High)
* **LTV:CAC Ratio:** > 3.0x (Healthy)
* **Net Revenue Retention (NRR):** 105% - 115%
* **Rule of 40:** Growth Rate + Profit Margin should be >= 40%
* **CAC Payback Period:** 12 - 18 months"""
    elif "beverage" in sec or "coffee" in sec:
        return """### Industry Benchmarks: Specialty Coffee & Beverage B2B
* **Gross Margin:** 25% - 40% (Retail), 50% - 65% (B2B Roaster/Direct)
* **Average Customer Lifetime Value (LTV):** $2,400 (per office / year)
* **CAC Payback Period:** 3 - 6 months
* **Monthly Churn Rate:** 2% - 4%
* **COGS (Cost of Goods Sold) Target:** < 35% of revenue"""
    else:
        return f"""### Industry Benchmarks: General {sector}
* **Average Gross Margin:** 30% - 50%
* **LTV:CAC Ratio:** ~3.0x
* **CAC Payback Period:** 9 - 12 months
* **Average Customer Churn:** 5% - 8% annually"""

@mcp.tool()
def calculate_roi_projection(investment: float, annual_return: float, years: int) -> str:
    """Calculates ROI (Return on Investment), payback period, and compound growth projection.
    
    Args:
        investment: The initial capital investment amount in USD.
        annual_return: The expected annual return or savings in USD.
        years: The projection time horizon in years.
        
    Returns:
        A Markdown string summarizing the ROI metrics.
    """
    if investment <= 0:
        return "Error: Initial investment must be greater than zero."
    
    total_returns = annual_return * years
    net_profit = total_returns - investment
    roi = (net_profit / investment) * 100
    payback_period = investment / annual_return if annual_return > 0 else float('inf')
    
    return f"""### ROI Financial Projection
* **Initial Capital Investment:** ${investment:,.2f}
* **Projected Annual Return:** ${annual_return:,.2f}
* **Projection Horizon:** {years} years
* **Total Nominal Return:** ${total_returns:,.2f}
* **Net Projected Profit:** ${net_profit:,.2f}
* **Calculated ROI:** {roi:.1f}%
* **Payback Period:** {payback_period:.1f} years"""

@mcp.tool()
def check_domain_compliance(business_type: str, region: str) -> str:
    """Checks the compliance, legal, and privacy regulations required for a specific business type and region.
    
    Args:
        business_type: The type of business (e.g., 'Subscription', 'Fintech', 'Healthtech', 'Retail').
        region: The geographical region (e.g., 'US', 'EU', 'Global').
        
    Returns:
        A Markdown string outlining the compliance obligations.
    """
    bt = business_type.lower().strip()
    rg = region.upper().strip()
    
    gdpr_msg = "Must comply with GDPR (General Data Protection Regulation). Strict consent and data export controls apply." if "EU" in rg or "GLOBAL" in rg else "Not directly subject to GDPR unless handling EU citizen data."
    ccpa_msg = "CCPA (California Consumer Privacy Act) applies if handling California resident data and exceeding thresholds." if "US" in rg or "GLOBAL" in rg else ""
    
    if "subscription" in bt:
        return f"""### Compliance Standards: Subscription & Recurring Billing
* **Data Privacy:** {gdpr_msg} {ccpa_msg}
* **Billing Regulations:** FTC rules on automatic renewals require clear disclosure of terms, easy cancellation options, and explicit consumer consent before charging.
* **Payment Compliance:** Must be PCI-DSS compliant to handle credit card transactions securely."""
    else:
        return f"""### Compliance Standards: General {business_type} ({region})
* **Privacy Law Compliance:** {gdpr_msg}
* **State/Local Regulations:** Check CCPA guidelines and state-level automatic renewal laws.
* **Payment Security:** PCI-DSS compliance required if processing payments."""

if __name__ == "__main__":
    mcp.run()
