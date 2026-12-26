def make_model(name, base, table):
    return type(name, (base,), {"table": table})
