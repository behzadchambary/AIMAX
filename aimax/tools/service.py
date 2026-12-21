TOOL_CODE = "code_assistant"
TOOL_NAME = "Code Assistant"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
