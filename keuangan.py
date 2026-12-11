
from collections import Counter
from datetime import date
import json
from uuid import uuid4

from nicegui import ui

CATEGORIES = ["Food & Drinks", "Makeup & Skincare", "Transportation", "Entertainment",
            "Shopping", "Other", "Salary"]
TYPES = {"income": "Income", "expense": "Expense"}
SEED_TRANSACTIONS = [
    {"id": 1, "type": "income", "amount": 9000000, "category": "Salary", "date": "2025-05-01", "description": "Monthly salary"},
    {"id": 2, "type": "expense", "amount": 425000, "category": "Food & Drinks", "date": "2025-05-03", "description": "Weekly groceries"},
    {"id": 3, "type": "expense", "amount": 230000, "category": "Transportation", "date": "2025-05-05", "description": "Ride & fuel"},
    {"id": 4, "type": "expense", "amount": 345000, "category": "Shopping", "date": "2025-05-07", "description": "Study supplies"},
    {"id": 5, "type": "expense", "amount": 250000, "category": "Entertainment", "date": "2025-05-09", "description": "Movie night"},
]
SEED_BUDGETS = [dict(category=k, limit=v) for k, v in zip(
    CATEGORIES, [1500000, 800000, 1000000, 600000, 1200000, 500000])]

def rupiah(amount):
    return ("-" if amount < 0 else "") + f"Rp{abs(amount):,.0f}".replace(",", ".")

class Ledger:
    def __init__(self):
        self.transactions = []
        self.budgets = []

    async def load(self):
        for name, initial in (("transactions", SEED_TRANSACTIONS), ("budgets", SEED_BUDGETS)):
            key = json.dumps("celengan-" + name)
            rows = await ui.run_javascript(f"""
                const raw = localStorage.getItem({key});
                return raw === null ? {json.dumps(initial)} : JSON.parse(raw);
            """)
            if not isinstance(rows, list):
                raise ValueError("Format data tersimpan tidak dikenali.")
            setattr(self, name, rows)

    async def change(self, name, field, identifier, new_row=None):
        key, field_js, id_js, row_js, initial = map(json.dumps, (
            "celengan-" + name, field, identifier, new_row,
            SEED_TRANSACTIONS if name == "transactions" else SEED_BUDGETS))
        try:
            rows = await ui.run_javascript(f"""
                const key = {key}, field = {field_js}, id = {id_js}, row = {row_js};
                const rows = JSON.parse(localStorage.getItem(key)) ?? {initial};
                const i = rows.findIndex(r => r[field] === id);
                if (row === null) {{ if (i >= 0) rows.splice(i, 1); }}
                else if (i >= 0) rows[i] = row;
                else rows.unshift(row);
                localStorage.setItem(key, JSON.stringify(rows));
                return rows;
            """)
        except Exception:
            ui.notify("Gagal menyimpan. Periksa izin penyimpanan browser lalu coba lagi.", type="negative")
            return False
        setattr(self, name, rows)
        return True

    def months(self):
        return sorted({row["date"][:7] for row in self.transactions}, reverse=True)

    def categories(self):
        return list(dict.fromkeys([*CATEGORIES, *(r["category"] for r in self.transactions),
                                   *(b["category"] for b in self.budgets)]))

    def totals(self, kind, rows=None):
        return sum(r["amount"] for r in (self.transactions if rows is None else rows) if r["type"] == kind)

def metric(label, value, note="", icon=None):
    with ui.card().classes("metric"):
        with ui.row().classes("metric-label"):
            if icon:
                ui.element("img").props(f'src=/art/{icon}.svg alt="" width=24 height=24')
            ui.label(label)
        ui.label(value).classes("metric-value")
        if note:
            ui.label(note).classes("metric-note")

def dialog_heading(title, dialog):
    with ui.row().classes("section-head"):
        ui.label(title).classes("section-title")
        ui.button(icon="close", on_click=dialog.close).props('flat dense aria-label="Tutup"').classes("close-btn")

def transaction_dialog(ledger, refresh, row=None):
    row = row or {}
    with ui.dialog() as dialog, ui.card().classes("form-card"):
        dialog_heading("Edit transaksi" if row else "Edit transaction", dialog)
        kind = ui.select(TYPES, label="Type", value=row.get("type", "expense"))
        amount = ui.number("Amount (Rp)", value=row.get("amount"), min=1, step=1)
        category = ui.select(ledger.categories(), label="Category", value=row.get("category", CATEGORIES[0]))
        day = ui.input("Date", value=row.get("date", date.today().isoformat())).props("type=date")
        description = ui.input("Description", value=row.get("description", ""))

        async def save():
            try:
                parsed_day = date.fromisoformat(day.value).isoformat()
                if not amount.value or amount.value < 1 or not float(amount.value).is_integer():
                    raise ValueError
            except (TypeError, ValueError):
                ui.notify("Isi tanggal yang valid dan nominal rupiah bulat positif.", type="warning")
                return
            item = dict(id=row.get("id", uuid4().int >> 80), type=kind.value, amount=int(amount.value),
                        category=category.value, date=parsed_day, description=(description.value or "").strip())
            if await ledger.change("transactions", "id", item["id"], item):
                dialog.close()
                refresh()

        with ui.row():
            ui.button("Cancel", on_click=dialog.close).props("flat")
            ui.button("Save Transaction", on_click=save)
    dialog.on("hide", dialog.delete)
    dialog.open()

def transactions(ledger, refresh):
    with ui.card().classes("panel transaction-panel"):
        with ui.row().classes("filters transaction-tools"):
            kind = ui.toggle({"all": "All", **TYPES}, value="all").props('no-caps unelevated toggle-color=white toggle-text-color=pink-9 aria-label="Jenis transaksi"')
            query = ui.input("Cari transaksi").props("outlined dense rounded clearable")
            category = ui.select(["All", *ledger.categories()], value="All", label="Category").props("outlined dense")
            day = ui.input("Date").props("outlined dense type=date clearable")
        headers = [("description", "Description"), ("category", "Category"), ("date", "Date"),
                ("nominal", "Amount"), ("actions", "Actions")]
        table = ui.table(columns=[dict(name=k, label=v, field=k, align="left") for k, v in headers],
                        rows=[], row_key="id", pagination=8).classes("data-table").props('flat no-data-label="Tidak ada transaksi yang cocok"')
        table.add_slot("body-cell-description", '''
            <q-td :props="props"><span class="direction" :class="props.row.type" aria-hidden="true">{{ props.row.type === 'income' ? '↗' : '↙' }}</span>{{ props.value }}</q-td>''')
        table.add_slot("body-cell-category", '<q-td :props="props"><span class="category-tag">{{ props.value }}</span></q-td>')
        table.add_slot("body-cell-nominal", '<q-td :props="props" :class="props.row.type">{{ props.value }}</q-td>')
        table.add_slot("body-cell-actions", '''
            <q-td :props="props" class="text-no-wrap">
                <q-btn flat dense class="row-action edit" icon="img:/art/edit.svg" aria-label="Edit" title="Edit" @click="$parent.$emit('edit', props.row.id)" />
                <q-btn flat dense class="row-action hapus" icon="img:/art/hapus.svg" aria-label="Hapus" title="Hapus" @click="$parent.$emit('remove', props.row.id)" />
            </q-td>''')

        def filter_rows():
            shown = []
            for r in sorted(ledger.transactions, key=lambda x: x["date"], reverse=True):
                if (kind.value not in ("all", r["type"]) or category.value not in ("All", r["category"])
                    or (day.value and r["date"] != day.value)):
                    continue
                if (query.value or "").casefold() in (r["description"] + " " + r["category"]).casefold():
                    sign = "+" if r["type"] == "income" else "-"
                    shown.append(dict(r, nominal=sign + rupiah(r["amount"])))
            table.rows = shown

        def edit(e):
            row = next((r for r in ledger.transactions if r["id"] == e.args), None)
            if row:
                transaction_dialog(ledger, refresh, row)

        async def remove(e):
            if await ledger.change("transactions", "id", e.args):
                refresh()

        table.on("edit", edit)
        table.on("remove", remove)
        for field in (kind, category, query, day):
            field.on_value_change(filter_rows)
        filter_rows()

def budget_page(ledger, refresh, header_tools):
    def budget_dialog(row=None):
        categories = [c for c in CATEGORIES[:-1] if all(b["category"] != c for b in ledger.budgets)]
        if row:
            categories = [row["category"]]
        with ui.dialog() as dialog, ui.card().classes("form-card"):
            dialog_heading("Edit anggaran" if row else "Tambah budget", dialog)
            category = ui.select(categories, value=categories[0] if categories else None,
                                label="Category", with_input=True, new_value_mode="add-unique")
            limit = ui.number("Monthly limit (Rp)", min=1, step=1, value=row["limit"] if row else None)
            async def save():
                cat = (category.value or "").strip()
                if not cat or not limit.value or limit.value <= 0 or not float(limit.value).is_integer():
                    ui.notify("Fill in the category and monthly budget limit in positive integer Rupiah.", type="warning")
                    return
                if any(b["category"] == cat and (not row or cat != row["category"]) for b in ledger.budgets):
                    ui.notify("Category already has a budget. Use Edit.", type="warning")
                    return
                if await ledger.change("budgets", "category", row["category"] if row else cat,
                                    dict(category=cat, limit=int(limit.value))):
                    dialog.close()
                    refresh()
            with ui.row():
                ui.button("Cancel", on_click=dialog.close).props("flat")
                ui.button("Save budget", on_click=save)
        dialog.on("hide", dialog.delete)
        dialog.open()

    def erase(category):
        async def delete():
            if await ledger.change("budgets", "category", category):
                refresh()
        return delete

    with header_tools:
        months = ledger.months() or [date.today().isoformat()[:7]]
        month = ui.select(months, value=months[0], label="Bulan transaksi")
        ui.button("Tambah budget", icon="img:/art/tambah.svg", color=None, on_click=lambda: budget_dialog()).classes("add-btn")
    @ui.refreshable
    def cards():
        spent = Counter()
        for r in ledger.transactions:
            if r["type"] == "expense" and r["date"].startswith(month.value):
                spent[r["category"]] += r["amount"]
        total = sum(b["limit"] for b in ledger.budgets)
        used = sum(spent[b["category"]] for b in ledger.budgets)
        percent = round(100 * used / total) if total else 0
        with ui.element("section").classes("budget-health"):
            with ui.column().classes("health-ring"):
                ui.label(f"{percent}%")
                ui.label("terpakai")
            with ui.column().classes("title-group"):
                ui.label("Monthly Budget Health").classes("metric-label")
                ui.label("Aduhh km over budget!!" if used > total else "Hebat, km ngga over budget!" if total else "Belum ada budgetnya").classes("section-title")
                ui.label(f"{rupiah(used)} dipakai dari {rupiah(total)}").classes("muted")
            ui.element("img").props('src=/art/sapa.svg alt="" width=107 height=125')
        with ui.element("div").classes("budget-grid"):
            for b in ledger.budgets:
                cat = b["category"]
                with ui.card().classes("panel budget-card"):
                    with ui.row().classes("budget-head"):
                        ui.label(cat[:1]).classes("category-initial")
                        with ui.column().classes("title-group"):
                            ui.label(cat).classes("budget-name")
                            ui.label("Over budget" if spent[cat] > b["limit"] else "On track").classes("metric-note")
                        with ui.row().classes("row-actions"):
                            ui.button(icon="img:/art/edit.svg", on_click=lambda _, b=b: budget_dialog(b)).classes("row-action edit").props('flat dense aria-label="Edit"')
                            ui.button(icon="img:/art/hapus.svg", on_click=erase(cat)).classes("row-action hapus").props('flat dense aria-label="Hapus"')
                    with ui.row().classes("spend-line"):
                        ui.label(rupiah(spent[cat])).classes("section-title")
                        ui.label(f"dari {rupiah(b['limit'])}").classes("metric-note")
                    share = spent[cat] / b["limit"] if b["limit"] else 0
                    ui.linear_progress(min(1, share), color="positive", show_value=False).classes("w-full")
                    with ui.row().classes("section-head metric-note"):
                        ui.label(f"{share:.0%} terpakai")
                        ui.label(f"Sisa {rupiah(b['limit'] - spent[cat])}")
    month.on_value_change(cards.refresh)
    cards()

def finance_page(ledger, header_tools):
    months = ledger.months()
    if not months:
        ui.label("Catat satu transaksi untuk melihat tren keuangan.")
        return
    last = date.fromisoformat(months[0] + "-01")
    with header_tools:
        period = ui.select(["3 bulan", "6 bulan", "Tahun transaksi terakhir"], value="6 bulan", label="Periode").props("outlined dense")
    @ui.refreshable
    def charts():
        length = {"3 bulan": 3, "6 bulan": 6, "Tahun transaksi terakhir": last.month}[period.value]
        month_id = last.year * 12 + last.month - 1
        keys = [f"{i // 12:04}-{i % 12 + 1:02}" for i in range(month_id - length + 1, month_id + 1)]
        income, expense, cats = Counter(), Counter(), Counter()
        opening = 0
        for r in ledger.transactions:
            key = r["date"][:7]
            if key < keys[0]:
                opening += r["amount"] if r["type"] == "income" else -r["amount"]
            if key in keys:
                (income if r["type"] == "income" else expense)[key] += r["amount"]
                if r["type"] == "expense":
                    cats[r["category"]] += r["amount"]
        balance = []
        for k in keys:
            opening += income[k] - expense[k]
            balance.append(opening)
        with ui.element("div").classes("metric-grid"):
            metric("Rata-rata pemasukan / bulan", rupiah(sum(income.values()) / length))
            metric("Rata-rata pengeluaran / bulan", rupiah(sum(expense.values()) / length))
            for label, fn in (("Pengeluaran tertinggi", max), ("Pengeluaran terendah", min)):
                k = fn(keys, key=lambda k: expense[k])
                metric(label, k, rupiah(expense[k]))
        def monthly_chart(title, values, trend=False):
            with ui.card().classes("panel trend" if trend else "panel"):
                ui.label(title).classes("section-title")
                ui.label(f"{keys[0]} sampai {keys[-1]}").classes("metric-note")
                ui.echart({
                    "textStyle": {"fontFamily": "Nunito"}, "tooltip": {"trigger": "axis"},
                    "color": ["#fa80c6"] if trend else ["#53cbcc", "#ff985f"],
                    "grid": {"containLabel": True, "left": 8, "right": 12, "top": 15, "bottom": 35},
                    "legend": {"bottom": 0}, "xAxis": {"type": "category", "data": keys, "boundaryGap": False,
                                                    "axisLabel": {"alignMinLabel": "left", "alignMaxLabel": "right", "hideOverlap": True}},
                    "yAxis": {"type": "value", "axisLabel": {"formatter": "{value}"}},
                    "series": [{"name": k, "type": "line", "smooth": trend, "showSymbol": False,
                                **({"areaStyle": {"opacity": .14}} if trend else {}), "data": v}
                            for k, v in values.items()]
                }).classes("chart")
        with ui.element("div").classes("finance-grid"):
            monthly_chart("Pemasukan dan pengeluaran", {"Income": [income[k] for k in keys],
                                                        "Expense": [expense[k] for k in keys]})
            with ui.card().classes("panel"):
                ui.label("Pengeluaran per kategori").classes("section-title")
                if cats:
                    overall = sum(cats.values())
                    total = rupiah(overall)
                    colors = ["#603faf", "#ff6b59", "#499ffb", "#ffd23f", "#49ba88", "#de78bb"]
                    slices = [{"name": k, "value": v, "itemStyle": {"color": colors[i % len(colors)]}}
                            for i, (k, v) in enumerate(cats.items())]
                    with ui.row().classes("categories-body"):
                        with ui.element("div").classes("expense-donut"):
                            ui.echart({"tooltip": {"trigger": "item"}, "series": [{"type": "pie", "radius": [48, 56],
                                    "label": {"show": False}, "data": slices}]}).classes("donut-chart")
                            with ui.element("div").classes("expense-total"):
                                ui.label("Total")
                                ui.label(total).classes("total-amount").style(f"--amount-length:{len(total)}")
                        with ui.column().classes("category-list"):
                            for item in slices:
                                with ui.row().classes("legend-row"):
                                    ui.element("i").style(f"background:{item['itemStyle']['color']}")
                                    ui.label(item["name"])
                                    ui.label(f"{item['value'] / overall:.0%}")
                else:
                    ui.label("Belum ada pengeluaran pada periode ini.")
        monthly_chart("Saldo akhir bulan", {"Saldo": balance}, trend=True)
    period.on_value_change(charts.refresh)
    charts()