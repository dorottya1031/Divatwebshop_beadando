import csv
from dataclasses import asdict
from pathlib import Path

from ._records import MODELS, field_names, record_from_values


def write_csv(dataset, folder: Path) -> None:
    for name, model in MODELS.items():
        with (folder / f"{name}.csv").open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=field_names(model), delimiter=";")
            writer.writeheader()
            writer.writerows(asdict(record) for record in dataset[name])


def read_csv(folder: Path):
    dataset = {}
    for name, model in MODELS.items():
        with (folder / f"{name}.csv").open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file, delimiter=";")
            dataset[name] = [record_from_values(model, row) for row in reader]
    return dataset
