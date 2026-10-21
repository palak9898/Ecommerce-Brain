import pytest
from tools.access_control import agent_context, ToolAccessError
from tools.identities import Agents
from tools import sales_tools, inventory_tools, action_tools


def test_sales_agent_can_call_sales_tool():
    with agent_context(Agents.SALES):
        sales_tools.get_daily_metrics("2024-01-01", "2024-01-02")  # should not raise ToolAccessError


def test_inventory_agent_cannot_call_sales_tool():
    with agent_context(Agents.INVENTORY):
        with pytest.raises(ToolAccessError):
            sales_tools.get_daily_metrics("2024-01-01", "2024-01-02")


def test_no_agent_context_denied():
    with pytest.raises(ToolAccessError):
        inventory_tools.get_stock_status("2024-01-01")


def test_only_action_executor_can_run_actions():
    with agent_context(Agents.SUPERVISOR):
        with pytest.raises(ToolAccessError):
            action_tools.pause_campaign("Festive Sale")

    with agent_context(Agents.SYNTHESIZER):
        with pytest.raises(ToolAccessError):
            action_tools.restock("ELEC-001", 100)


def test_action_executor_allowed_identity_passes_gate():
    with agent_context(Agents.ACTION_EXECUTOR):
        try:
            action_tools.pause_campaign("Festive Sale")
        except ToolAccessError:
            pytest.fail("action_executor should pass the access gate")