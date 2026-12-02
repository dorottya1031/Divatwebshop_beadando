from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.axis import ChartLines
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.data_source import AxDataSource, NumData, NumVal, StrData, StrVal
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.utils import get_column_letter

from ..model_dataclasses import Order, Product


@dataclass(frozen=True)
class Sale:
    day: date
    category: str
    product: str
    quantity: int
    unit_price: int

    @property
    def revenue(self) -> int:
        return self.quantity * self.unit_price


def summary_rows(sales: list[Sale]):
    if not sales:
        return [], []

    monthly_totals = defaultdict(lambda: [0, 0])
    category_revenue = defaultdict(int)
    for sale in sales:
        month = sale.day.replace(day=1)
        monthly_totals[month][0] += sale.quantity
        monthly_totals[month][1] += sale.revenue
        category_revenue[sale.category] += sale.revenue

    month = min(sale.day for sale in sales).replace(day=1)
    last_month = max(sale.day for sale in sales).replace(day=1)
    months = [month]
    while month < last_month:
        month = date(month.year + month.month // 12, month.month % 12 + 1, 1)
        months.append(month)

    monthly_rows = [(month, *monthly_totals[month]) for month in months]
    category_rows = sorted(category_revenue.items(), key=lambda row: (-row[1], row[0]))
    return monthly_rows, category_rows


def add_sales(sheet, sales: list[Sale]) -> None:
    sheet.append(["Dátum", "Kategória", "Termék", "Darab", "Egységár (Ft)", "Árbevétel (Ft)"])
    for row, sale in enumerate(sales, start=2):
        sheet.append([sale.day, sale.category, sale.product, sale.quantity, sale.unit_price, f"=D{row}*E{row}"])
        sheet.cell(row, 1).number_format = "yyyy-mm-dd"
        sheet.cell(row, 2).data_type = "s"
        sheet.cell(row, 3).data_type = "s"

    total_row = len(sales) + 2
    sheet.cell(total_row, 1, "Összesen")
    for column in ("D", "F"):
        sheet[f"{column}{total_row}"] = f"=SUM({column}2:{column}{total_row - 1})" if sales else 0


def write_summary_header(sheet, header_row: int, label: str) -> None:
    for column, value in enumerate((label, "Eladott darab", "Árbevétel (Ft)"), start=8):
        sheet.cell(header_row, column, value)


def add_monthly_summary(sheet, months: list[date], last_row: int) -> None:
    write_summary_header(sheet, 1, "Hónap")
    dates = f"$A$2:$A${last_row}"
    for row, month in enumerate(months, start=2):
        sheet.cell(row, 8, month).number_format = "yyyy-mm"
        criteria = f'{dates},">="&H{row},{dates},"<="&EOMONTH(H{row},0)'
        sheet.cell(row, 9, f"=SUMIFS($D$2:$D${last_row},{criteria})")
        sheet.cell(row, 10, f"=SUMIFS($F$2:$F${last_row},{criteria})")


def add_category_summary(sheet, header_row: int, categories: list[str], last_row: int) -> None:
    write_summary_header(sheet, header_row, "Kategória")
    for row, name in enumerate(categories, start=header_row + 1):
        sheet.cell(row, 8, name).data_type = "s"
        matches = f"--EXACT($B$2:$B${last_row},H{row})"
        sheet.cell(row, 9, f"=SUMPRODUCT({matches},$D$2:$D${last_row})")
        sheet.cell(row, 10, f"=SUMPRODUCT({matches},$F$2:$F${last_row})")


def make_chart(
    report, first_row: int, value_column: int, points: list[tuple[str, int]],
    *, title: str, color: str,
):
    last_row = first_row + len(points) - 1
    chart = BarChart()
    chart.title = title
    chart.title.overlay = False
    chart.varyColors = False
    chart.x_axis.delete = False
    chart.x_axis.axPos = "b"
    chart.x_axis.tickLblPos = "low"
    chart.x_axis.tickLblSkip = 1
    chart.y_axis.delete = False
    chart.y_axis.axPos = "l"
    chart.y_axis.tickLblPos = "nextTo"
    chart.y_axis.scaling.min = 0
    chart.y_axis.numFmt = "#,##0"
    gridlines = GraphicalProperties()
    gridlines.line.solidFill = "DDE4EC"
    chart.y_axis.majorGridlines = ChartLines(spPr=gridlines)
    chart.dataLabels = DataLabelList(
        dLblPos="outEnd",
        showVal=True,
        showSerName=False,
        showCatName=False,
        showLegendKey=False,
        showPercent=False,
        showBubbleSize=False,
        showLeaderLines=False,
        numFmt="#,##0",
    )
    chart.legend = None
    chart.width, chart.height = 25, 9.5
    chart.add_data(Reference(report, min_col=value_column, min_row=first_row, max_row=last_row))
    series = chart.series[0]
    series.graphicalProperties.solidFill = color
    series.graphicalProperties.line.noFill = True
    series.cat = AxDataSource(strLit=StrData(
        ptCount=len(points), pt=[StrVal(idx=i, v=label) for i, (label, _) in enumerate(points)]
    ))
    series.val.numRef.numCache = NumData(
        ptCount=len(points), pt=[NumVal(idx=i, v=value) for i, (_, value) in enumerate(points)]
    )
    return chart


def add_sales_charts(workbook: Workbook, report, monthly_rows, category_rows, category_header: int) -> None:
    sheet = workbook.create_sheet("Diagramok")
    sheet.sheet_view.showGridLines = False
    if not monthly_rows:
        sheet["A1"] = "Nincs értékesítési adat."
        return

    monthly_revenue = [(month.strftime("%Y-%m"), revenue) for month, _, revenue in monthly_rows]
    monthly_units = [(month.strftime("%Y-%m"), quantity) for month, quantity, _ in monthly_rows]
    sheet.add_chart(
        make_chart(report, 2, 10, monthly_revenue, title="Havi árbevétel (Ft)", color="365C8D"),
        "B2",
    )
    sheet.add_chart(
        make_chart(report, category_header + 1, 10, category_rows,
                   title="Árbevétel kategóriánként (Ft)", color="2A776C"),
        "B22",
    )
    sheet.add_chart(
        make_chart(report, 2, 9, monthly_units, title="Havonta eladott mennyiség (db)", color="785576"),
        "B42",
    )


def add_sales_report(workbook: Workbook, orders: list[Order], products: list[Product]) -> None:
    products_by_id = {product.product_id: product for product in products}
    sales = []
    for order in orders:
        product = products_by_id[order.product_id]
        sales.append(Sale(order.date, product.category, product.name, order.quantity, product.price))

    monthly_rows, category_rows = summary_rows(sales)
    months = [month for month, _, _ in monthly_rows]
    categories = [category for category, _ in category_rows]
    workbook.calculation.calcMode = "auto"
    sheet = workbook.create_sheet("Értékesítés")
    for column, width in enumerate((16, 17, 24, 10, 15, 17, 3, 17, 16, 17), start=1):
        sheet.column_dimensions[get_column_letter(column)].width = width

    add_sales(sheet, sales)
    last_row = len(sales) + 1
    add_monthly_summary(sheet, months, last_row)
    category_header = len(months) + 3
    add_category_summary(sheet, category_header, categories, last_row)
    add_sales_charts(workbook, sheet, monthly_rows, category_rows, category_header)
