from demo import run_examples


def assess(checkpoint, decision, effects, receipt_confirmed, deduplicates, authorized):
    raise NotImplementedError("Сверь право, сохранённый шаг и наблюдаемые эффекты")


if __name__ == "__main__":
    run_examples(assess)
