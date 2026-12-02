from dataclasses import asdict
from pathlib import Path

from openpyxl import Workbook, load_workbook

from ._records import MODELS, field_names, record_from_values
from .riport import add_sales_report


def write_xlsx(dataset, path: Path) -> None:
    workbook = Workbook()
    workbook.remove(workbook.active)
    for name, model in MODELS.items():
        sheet = workbook.create_sheet(name)
        sheet.append(field_names(model))
        for record in dataset[name]:
            sheet.append(list(asdict(record).values()))
            for cell in sheet[sheet.max_row]:
                if isinstance(cell.value, str):
                    cell.data_type = "s"
    add_sales_report(workbook, dataset["orders"], dataset["products"])
    workbook.save(path)
    workbook.close()


def read_xlsx(path: Path):
    workbook = load_workbook(path, read_only=True)
    try:
        dataset = {}
        for name, model in MODELS.items():
            rows = workbook[name].values
            header = next(rows)
            dataset[name] = [
                record_from_values(model, dict(zip(header, row, strict=True)))
                for row in rows
            ]
        return dataset
    finally:
        workbook.close()
