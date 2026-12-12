"""Show two read-only lookups in a fixed, synthetic hotel card."""

import json


HOTEL_CARD = {
    "check-in": {"text": "Заезд с 15:00.", "source": "hotel-handbook#arrival"},
}


def show_step(node: str, **fields: object) -> None:
    print(f"{node}: {json.dumps(fields, ensure_ascii=False)}")


def compare_event_updates() -> None:
    previous = ["открыта справка"]
    update = ["проверена дата"]
    show_step("replace", events=update)
    show_step("append", events=[*previous, *update])


def show_trace() -> None:
    compare_event_updates()
    for topic in ("check-in", "parking"):
        print(f"topic: {topic}")
        show_step("START", topic=topic, evidence=None, events=[])
        events = ["intake"]
        show_step("intake", events=events)

        evidence = HOTEL_CARD.get(topic)
        events = [*events, "retrieve"]
        show_step("retrieve", evidence=evidence, events=events)
        if evidence is None:
            route = "abstain"
            show_step(
                route,
                result=None,
                message="В доступных материалах нет сведений о парковке.",
                events=[*events, route],
            )
        else:
            route = "answer"
            show_step(
                route,
                result=evidence["text"],
                source=evidence["source"],
                events=[*events, route],
            )
        show_step("END", route=route)


if __name__ == "__main__":
    show_trace()
