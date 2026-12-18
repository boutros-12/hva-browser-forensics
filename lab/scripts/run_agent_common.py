"""Helper shared by run_config.py and run_mixed.py (copied from run_agent.py)."""
def transcript(messages):
    """Full agent transcript (every code cell + timestamps), with screenshots/base64 blobs left out."""
    try:
        from pydantic_ai.messages import ModelMessagesTypeAdapter
        data = ModelMessagesTypeAdapter.dump_python(messages, mode="json")
    except Exception as e:
        return {"unserialisable": repr(e)}
    def strip(x):
        if isinstance(x, dict): return {k: strip(v) for k, v in x.items()}
        if isinstance(x, list): return [strip(v) for v in x]
        if isinstance(x, str) and len(x) > 20000: return f"<omitted {len(x)} chars>"
        return x
    return strip(data)
