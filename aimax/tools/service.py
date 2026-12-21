TOOL_CODE = "smart_memory"
TOOL_NAME = "Smart Memory"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
