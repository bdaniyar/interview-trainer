def budget_trace(events, steps, calls, output_bytes):
    raise NotImplementedError


if __name__ == "__main__":
    print(budget_trace([("model",0),("tool",3),("model",0)],1,1,8))
