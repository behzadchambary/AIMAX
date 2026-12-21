TOOL_CODE = "data_analysis"
TOOL_NAME = "Data Analysis"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
