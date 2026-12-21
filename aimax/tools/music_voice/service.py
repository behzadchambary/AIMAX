TOOL_CODE = "music_voice"
TOOL_NAME = "Music & Voice Studio"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
