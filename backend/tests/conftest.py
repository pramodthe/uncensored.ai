import sys
import types


agents_module = types.ModuleType('app.agents')
agents_module.run_agent = lambda *args, **kwargs: {"text": "", "sources": [], "tool_runs": []}

sys.modules.setdefault('app.agents', agents_module)
