def choose_next(proposal, consent, current, effect, now):
    bindings = ("owner", "arguments", "id")
    if current.get("allowed") is not True or any(proposal[k] != current.get(k) for k in bindings):
        return "deny"
    if effect is not None:
        if any(proposal[k] != effect.get(k) for k in bindings):
            return "deny"
        return "reconcile"
    if (current.get("version") != proposal["version"] or now >= proposal["expires"]
            or not isinstance(consent,dict) or consent.get("allow") is not True
            or any(proposal[k] != consent.get(k) for k in (*bindings,"version","expires"))):
        return "deny"
    return "execute"


if __name__ == "__main__":
    p = {"owner":"alice","arguments":(42,),"version":3,"id":"one","expires":10}
    print(choose_next(p, p | {"allow":True}, p | {"allowed":True}, None, 8))
