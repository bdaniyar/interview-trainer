def normalize_reply(blocks, finish_reason=None, usage=None):
    if not isinstance(blocks, (list, tuple)):
        raise ValueError("blocks must be a sequence")
    chunks, refused = [], finish_reason in ("refusal", "content_filter")
    for block in blocks:
        if not isinstance(block, dict) or not isinstance(block.get("type"), str):
            raise ValueError("invalid block")
        if block["type"] == "refusal":
            refused = True
        if block["type"] == "text":
            if not isinstance(block.get("text"), str):
                raise ValueError("invalid text")
            chunks.append(block["text"])
    counters = None
    if isinstance(usage, dict):
        keys = ("input_tokens", "output_tokens", "cached_tokens")
        a, b, cached = (usage.get(k) for k in keys)
        if (all(type(n) is int and n >= 0 for n in (a, b)) and
                (cached is None or type(cached) is int and 0 <= cached <= a)):
            counters = dict(zip(keys, (a, b, cached)))
    text = "".join(chunks)
    if refused:
        return {"status": "refusal", "text": None, "usage": counters}
    if finish_reason not in (None, "stop", "end_turn") or not text.strip():
        return {"status": "incomplete", "text": None, "usage": counters}
    return {"status": "completed", "text": text, "usage": counters}


if __name__ == "__main__":
    print(normalize_reply([{"type": "text", "text": "Сәлем!"}]))
