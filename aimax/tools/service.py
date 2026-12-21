TOOL_CODE = "website_builder"
TOOL_NAME = "Website Builder"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
