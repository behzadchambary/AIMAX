TOOL_CODE = "content_studio"
TOOL_NAME = "Content Studio"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
