def migration_map(components, capabilities):
    rules = {
        "provider": ("chat_model", ("deadline", "usage", "errors")),
        "chat_input": ("messages", ("validation",)),
        "booking_lookup": ("tool", ("authorization", "validation")),
        "retrieval": ("retriever", ("authorization", "provenance")),
        "request_policy": ("middleware", ("deadline", "authorization", "errors")),
    }

    def validated(values, allowed):
        if not isinstance(values, (tuple, list)) or any(
            not isinstance(v, str) or v not in allowed for v in values
        ) or len(set(values)) != len(values):
            raise ValueError("invalid identifiers")
        return values

    validated(components, rules)
    supported = set(validated(capabilities, {rule[0] for rule in rules.values()}))
    return [
        {"component": name, "adapter": rules[name][0] if rules[name][0] in supported else "direct",
         "app_checks": list(rules[name][1])}
        for name in components
    ]


if __name__ == "__main__":
    print(migration_map(["retrieval", "provider"], ["chat_model"]))
