import pytest
from memory.retrieval import retrieve_similar_incidents
from tools.access_control import agent_context, ToolAccessError
from tools.identities import Agents


def test_retrieve_requires_memory_identity():
    with pytest.raises(ToolAccessError):
        retrieve_similar_incidents("stock out sales drop")


@pytest.mark.integration
def test_retrieve_finds_inventory_incident():
    with agent_context(Agents.MEMORY):
        results = retrieve_similar_incidents(
            "A top-selling electronics product went out of stock while a campaign kept driving traffic to it",
            top_k=3,
        )
    assert results and results[0]["incident_id"] == "INC-A"
    assert results[0]["root_cause_category"] == "inventory"


@pytest.mark.integration
def test_memory_agent_end_to_end():
    from agents import memory_agent
    findings = memory_agent.run(
        "Smart Watch X went out of stock yesterday and sales dropped — similar to a past inventory issue."
    )
    assert findings.most_similar_incident_id in ("INC-A", "INC-B", "INC-C")