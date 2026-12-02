import argparse
import csv
import os
from getpass import getpass
from pathlib import Path

from src.data.basic.generator import generate_dataset
from src.data.basic.handler import csv_dict, my_json, xlsx
from src.data.basic.handler.oracle import create_schema, load_samples


COURSE_ORACLE_DSN = "codd.inf.unideb.hu:1521/ora21cp.inf.unideb.hu"
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "kimenet"


def export_samples(n: int, output: Path) -> None:
    dataset = generate_dataset(n)
    output.mkdir(parents=True, exist_ok=True)
    workbook_path = output / "webshop.xlsx"
    csv_dict.write_csv(dataset, output)
    my_json.write_json(dataset, output)
    xlsx.write_xlsx(dataset, workbook_path)

    for name, load, path in (
        ("CSV", csv_dict.read_csv, output),
        ("JSON", my_json.read_json, output),
        ("XLSX", xlsx.read_xlsx, workbook_path),
    ):
        if load(path) != dataset:
            raise ValueError(f"A visszaolvasott {name}-adatok eltérnek az eredetitől.")

    print(f"Elkészült {n} vásárló, {n} termék és {n} rendelés mintaadata.")
    print(f"Excel-fájl: {os.path.relpath(workbook_path)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Divatwebshop mintaadatainak kezelése.")
    parser.add_argument("--count", type=int, default=10, help="Rekordok száma típusonként.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Kimeneti mappa.")
    oracle = parser.add_mutually_exclusive_group()
    oracle.add_argument("--oracle-schema", action="store_true", help="A webshop Oracle-tábláinak létrehozása.")
    oracle.add_argument("--oracle-load", action="store_true", help="A mentett CSV-mintaadatok betöltése az Oracle-táblákba.")
    args = parser.parse_args()

    if args.oracle_schema or args.oracle_load:
        from oracledb import Error

        print("\n=== DIVATWEBSHOP | ORACLE ===")
        if args.oracle_load:
            try:
                dataset = csv_dict.read_csv(args.output)
            except (OSError, ValueError, KeyError, csv.Error) as error:
                parser.exit(1, f"[HIBA] A CSV-mintaadatokat nem sikerült beolvasni. {error}\n")
        user = os.environ.get("ORACLE_USER") or input("Kari Oracle-felhasználónév: ").strip()
        dsn = os.environ.get("ORACLE_DSN", COURSE_ORACLE_DSN)
        if not user:
            parser.error("Add meg az Oracle-felhasználónevedet.")
        password = getpass("Oracle-jelszó: ")
        print("\nKapcsolódás az Oracle-szerverhez…", flush=True)
        try:
            if args.oracle_load:
                counts = load_samples(dataset, user=user, dsn=dsn, password=password)
            else:
                create_schema(user=user, dsn=dsn, password=password)
        except (Error, RuntimeError, ValueError) as error:
            parser.exit(1, f"[HIBA] {error}\n")
        if args.oracle_load:
            print("\nElmentett új sorok")
            for table, count in counts.items():
                print(f"  [OK] {table:<20} {count:>4}")
        else:
            print("  [OK] Táblák          Vásárlók, termékek, rendelések")
            print("  [OK] Kulcsok         3 elsődleges, 2 külső")
        return

    if args.count < 0:
        parser.error("A darabszám nem lehet negatív.")
    export_samples(args.count, args.output)


if __name__ == "__main__":
    main()
