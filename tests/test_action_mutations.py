from tools.access_control import agent_context
from tools.identities import Agents
from tools import action_tools, inventory_tools


def test_restock_actually_mutates_inventory():
    with agent_context(Agents.ACTION_EXECUTOR):
        before = action_tools.restock("ELEC-002", 50, incident_id="INC-LIVE")
        assert before["after_qty"] == before["before_qty"] + 50

    with agent_context(Agents.INVENTORY):
        today_str = __import__("datetime").date.today().isoformat()
        status = inventory_tools.get_stock_status(today_str, sku="ELEC-002")
        assert status[0]["stock_qty"] == before["after_qty"]