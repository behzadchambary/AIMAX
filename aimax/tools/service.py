TOOL_CODE = "model_center"
TOOL_NAME = "Model Center"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
