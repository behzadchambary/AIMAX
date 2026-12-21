TOOL_CODE = "workflow"
TOOL_NAME = "AI Workflow"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
