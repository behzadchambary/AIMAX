"""Safe, explicit routing contract for AIBahar specialist engines."""
from .registry import ENGINE_SPECS, TOOL_ENGINE_MAP

class EngineNotReady(RuntimeError):
    def __init__(self, tool_id: str, engine_id: str, status: str):
        self.tool_id, self.engine_id, self.status = tool_id, engine_id, status
        super().__init__(f"AIBahar engine {engine_id!r} for tool {tool_id!r} is not ready ({status}).")

def get_engine_for_tool(tool_id: str):
    """Resolve a known AIMAX tool without fabricating a generation result."""
    engine_id = TOOL_ENGINE_MAP.get(tool_id)
    if not engine_id: raise KeyError(f"Unknown AIMAX tool: {tool_id}")
    spec = ENGINE_SPECS[engine_id]
    if spec["status"] != "foundation": raise EngineNotReady(tool_id, engine_id, spec["status"])
    return {"tool_id":tool_id,"engine_id":engine_id,"engine":spec}