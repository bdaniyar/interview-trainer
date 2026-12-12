from demo import run_examples


def assess(checkpoint, decision, effects, receipt_confirmed, deduplicates, authorized):
    if (
        type(checkpoint) is not str
        or checkpoint not in ("review", "delivery", "completed", "declined")
        or (decision is not None and type(decision) is not str)
        or decision not in (None, "approve", "decline")
        or type(effects) is not int
        or effects < 0
        or any(type(flag) is not bool for flag in (receipt_confirmed, deduplicates, authorized))
    ):
        raise ValueError("invalid incident evidence")

    if effects > 1 or effects and (decision != "approve" or not authorized):
        return "policy_failure"
    if not authorized:
        return "denied"
    if receipt_confirmed and effects != 1:
        return "inconsistent"

    if checkpoint == "review" and decision is None and effects == 0:
        return "awaiting_approval"
    if checkpoint == "declined" and decision == "decline" and effects == 0:
        return "declined"
    if checkpoint == "completed" and decision == "approve" and receipt_confirmed:
        return "verified"
    if checkpoint == "delivery" and decision == "approve":
        if receipt_confirmed:
            return "recover_receipt"
        return "retry" if deduplicates else "reconcile"
    return "inconsistent"


if __name__ == "__main__":
    run_examples(assess)
