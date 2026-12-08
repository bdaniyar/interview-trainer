def choose_next(proposal, consent, current, effect, now):
    raise NotImplementedError


if __name__ == "__main__":
    p = {"owner":"alice","arguments":(42,),"version":3,"id":"one","expires":10}
    print(choose_next(p, p | {"allow":True}, p | {"allowed":True}, None, 8))
