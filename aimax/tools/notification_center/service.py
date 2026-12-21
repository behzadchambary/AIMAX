TOOL_CODE = "notification_center"
TOOL_NAME = "Notification Center"
class ProviderNotConfigured(RuntimeError): pass
def execute(payload, user):
    raise ProviderNotConfigured(f"{TOOL_NAME} needs a real provider integration.")
