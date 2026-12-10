"""Show two read-only lookups in a fixed, synthetic hotel card."""

import json


HOTEL_CARD = {
    "check-in": {"text": "Заезд с 15:00.", "source": "hotel-handbook#arrival"},
}


def show_step(node: str, **fields: object) -> None:
    print(f"{node}: {json.dumps(fields, ensure_ascii=False)}")


def show_trace() -> None:
    for topic in ("check-in", "parking"):
        print(f"topic: {topic}")
        show_step("START", topic=topic, evidence=None, events=[])
        show_step("intake", events=["intake"])

        evidence = HOTEL_CARD.get(topic)
        show_step("retrieve", evidence=evidence, events=["intake", "retrieve"])
        if evidence is None:
            route = "abstain"
            show_step(
                route,
                result=None,
                message="В доступных материалах нет сведений о парковке.",
                events=["intake", "retrieve", route],
            )
        else:
            route = "answer"
            show_step(
                route,
                result=evidence["text"],
                source=evidence["source"],
                events=["intake", "retrieve", route],
            )
        show_step("END", route=route)


if __name__ == "__main__":
    show_trace()
