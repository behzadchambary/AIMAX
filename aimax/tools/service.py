TOOL_CODE = "game_studio"
TOOL_NAME = "Game Studio"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
