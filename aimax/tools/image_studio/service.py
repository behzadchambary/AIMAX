TOOL_CODE = "image_studio"
TOOL_NAME = "Image Studio"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
