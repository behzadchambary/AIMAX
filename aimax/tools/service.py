TOOL_CODE = "document_creator"
TOOL_NAME = "Document Creator"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
