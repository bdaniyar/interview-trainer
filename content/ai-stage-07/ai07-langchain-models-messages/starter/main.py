def normalize_reply(blocks, finish_reason=None, usage=None):
    raise NotImplementedError


if __name__ == "__main__":
    print(normalize_reply([{"type": "text", "text": "Сәлем!"}]))
