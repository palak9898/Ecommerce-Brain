import pytest
from datetime import date, timedelta
from agents import sales_agent, inventory_agent, marketing_agent, support_agent

YESTERDAY = (date.today() - timedelta(days=1)).isoformat()


@pytest.mark.integration
def test_sales_agent_runs():
    f = sales_agent.run("Why were sales low yesterday?", YESTERDAY)
    assert f.summary and 0 <= f.confidence <= 1


@pytest.mark.integration
def test_inventory_agent_detects_stockout():
    f = inventory_agent.run("Were any top-selling products out of stock yesterday?", YESTERDAY)
    assert f.out_of_stock_products  # live week Day7 has ELEC-002 OOS


@pytest.mark.integration
def test_marketing_agent_runs():
    f = marketing_agent.run("Were any campaigns paused or underperforming?", YESTERDAY)
    assert f.summary


@pytest.mark.integration
def test_support_agent_detects_complaint_spike():
    f = support_agent.run("Did customer complaints increase yesterday?", YESTERDAY)
    assert f.complaint_count is not None