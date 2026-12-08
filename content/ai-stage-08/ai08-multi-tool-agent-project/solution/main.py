def score_workflow(expected, observed, limits):
    outcome = expected["status"] == observed["status"]
    sequence = tuple(observed["order"]) in {tuple(order) for order in expected["orders"]}
    effects = type(observed["effects"]) is int and expected["effects"] == observed["effects"]
    resources = all(type(observed[key]) is int and 0 <= observed[key] <= limits[key] for key in ("steps", "calls"))
    return {"outcome":outcome, "sequence":sequence, "effects":effects, "resources":resources,
            "passed":outcome and sequence and effects and resources}


if __name__ == "__main__":
    print(score_workflow({"status":"done","orders":[["read"]],"effects":0},
                         {"status":"done","order":["read"],"effects":0,"steps":2,"calls":1},
                         {"steps":4,"calls":2}))
