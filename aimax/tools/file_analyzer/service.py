TOOL_CODE = "file_analyzer"
TOOL_NAME = "File Analyzer"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
