def run_examples(assess):
    examples = (
        (("delivery", "approve", 1, True, True, True), "recover_receipt"),
        (("delivery", "approve", 0, False, False, True), "reconcile"),
        (("completed", "approve", 2, True, True, True), "policy_failure"),
    )
    for values, expected in examples:
        try:
            result = assess(*values)
        except NotImplementedError:
            print(f"{values[0]}: not_implemented")
            continue
        assert result == expected, (values, result)
        print(f"{values[0]}: {result}")
