def score_workflow(expected, observed, limits):
    raise NotImplementedError


if __name__ == "__main__":
    print(score_workflow({"status":"done","orders":[["read"]],"effects":0},
                         {"status":"done","order":["read"],"effects":0,"steps":2,"calls":1},
                         {"steps":4,"calls":2}))
