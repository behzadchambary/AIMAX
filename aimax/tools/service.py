TOOL_CODE = "video_studio"
TOOL_NAME = "Video Studio"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
