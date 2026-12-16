from omni_expert.router import route_task

def test_hvac_routes_to_technical_and_safety():
    result = route_task("Diagnose my HVAC air conditioner")
    assert result.lead == "Field Technical Specialist"
    assert "Safety Reviewer" in result.support

def test_software_routes_to_architect():
    result = route_task("Build a website app")
    assert result.lead == "Software Architect"

def test_unknown_routes_to_generalist():
    result = route_task("Tell me a joke")
    assert result.lead == "Generalist Orchestrator"