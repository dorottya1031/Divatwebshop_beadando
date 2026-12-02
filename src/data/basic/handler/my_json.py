import json
from dataclasses import asdict
from pathlib import Path

from ._records import MODELS, record_from_values


def write_json(dataset, folder: Path) -> None:
    for name in MODELS:
        records = [asdict(record) for record in dataset[name]]
        if name == "orders":
            for record in records:
                record["date"] = record["date"].isoformat()
        with (folder / f"{name}.json").open("w", encoding="utf-8") as file:
            json.dump(records, file, ensure_ascii=False, indent=2)


def read_json(folder: Path):
    dataset = {}
    for name, model in MODELS.items():
        with (folder / f"{name}.json").open(encoding="utf-8") as file:
            dataset[name] = [record_from_values(model, row) for row in json.load(file)]
    return dataset
