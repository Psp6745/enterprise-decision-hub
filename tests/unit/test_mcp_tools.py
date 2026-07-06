from app.mcp_server import (
    search_competitor_financials,
    get_industry_benchmark,
    calculate_roi_projection,
    check_domain_compliance
)

def test_search_competitor_financials():
    res_starbucks = search_competitor_financials("Starbucks")
    assert "Starbucks" in res_starbucks
    assert "$36.0B" in res_starbucks

    res_nestle = search_competitor_financials("Nestle")
    assert "Nespresso" in res_nestle

    res_other = search_competitor_financials("Acme Corp")
    assert "Acme Corp" in res_other
    assert "Boutique regional provider" in res_other

def test_get_industry_benchmark():
    res_saas = get_industry_benchmark("SaaS")
    assert "SaaS" in res_saas
    assert "Rule of 40" in res_saas

    res_coffee = get_industry_benchmark("coffee")
    assert "Specialty Coffee" in res_coffee
    assert "COGS" in res_coffee

def test_calculate_roi_projection():
    res = calculate_roi_projection(100000, 25000, 5)
    assert "100,000.00" in res
    assert "25,000.00" in res
    assert "25.0%" in res
    assert "4.0 years" in res

    res_zero = calculate_roi_projection(0, 25000, 5)
    assert "Error" in res_zero

def test_check_domain_compliance():
    res_sub = check_domain_compliance("Subscription", "US")
    assert "GDPR" in res_sub
    assert "FTC rules" in res_sub
    assert "PCI-DSS" in res_sub

    res_other = check_domain_compliance("Retail", "EU")
    assert "GDPR" in res_other
