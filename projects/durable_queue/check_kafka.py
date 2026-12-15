"""Host-side trusted CLI smoke; broker and messages stay in the test network."""

import argparse
import json
from pathlib import Path
import subprocess
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-name", required=True)
    project = parser.parse_args().project_name
    if not project:
        parser.error("empty Compose project name")
    compose = [
        "docker",
        "compose",
        "-p",
        project,
        "-f",
        str(Path(__file__).with_name("compose.brokers.yml")),
    ]

    def cli(name, *args, input=None):
        result = subprocess.run(
            compose
            + [
                "exec",
                "-T",
                "-e",
                "KAFKA_HEAP_OPTS=-Xms32m -Xmx128m",
                "kafka",
                f"/opt/kafka/bin/{name}.sh",
                *args,
            ],
            input=input,
            text=True,
            capture_output=True,
            timeout=45,
            check=True,
        )
        return result.stdout.splitlines()

    topic = "learning-" + uuid4().hex
    common = ["--bootstrap-server", "localhost:9092"]
    cli(
        "kafka-topics",
        *common,
        "--create",
        "--topic",
        topic,
        "--partitions",
        "1",
        "--replication-factor",
        "1",
    )
    sent = ["first", "second"]
    reads = {}
    try:
        cli(
            "kafka-console-producer", *common, "--topic", topic, input="\n".join(sent) + "\n"
        )
        for suffix in ["a", "b"]:
            actual = cli(
                "kafka-console-consumer",
                *common,
                "--topic",
                topic,
                "--group",
                topic + suffix,
                "--from-beginning",
                "--max-messages",
                "2",
                "--timeout-ms",
                "15000",
            )
            assert actual == ["first", "second"], actual
            reads[suffix] = actual
    finally:
        cli("kafka-topics", *common, "--delete", "--topic", topic)
    print(
        json.dumps(
            dict(
                kafka_retained_replay=True,
                groups=len(reads),
                partitions=1,
                records=len(sent),
                kafka_sent=sent,
                kafka_reads=reads,
            )
        )
    )


if __name__ == "__main__":
    main()
