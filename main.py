import argparse
import json
from pathlib import Path

from nicegui import app, ui

from eksperimen import analysis_page, benchmark_page, lab_page
from keuangan import Ledger, budget_page, finance_page, metric, rupiah, transaction_dialog, transactions

HERE = Path(__file__).resolve().parent
app.add_static_file(url_path="/mascot.svg", local_file=HERE / "mascot.svg")

app.add_static_files("/fonts", HERE / "fonts")
app.add_static_files("/art", HERE / "assets")

PAGES = {
    "Beranda": ("beranda", "Halo, J!", "Bulan mana yang pengeluarannya paling besar?"),
    "Catat pengeluaran": ("transaksi", "Catat pengeluaran", "Pemasukan dan pengeluaran dalam rupiah."),
    "Budget Planner": ("budget", "Budget Planner", "Pantau batas pengeluaran bulanan per kategori."),
    "Financial Analytics": ("keuangan", "Financial Analytics", "Bandingkan arus kas dan lihat bulan dengan pengeluaran terbesar."),
    "Lihat langkah": ("lab", "Bubble Sort", "Ikuti perbandingan dua nominal yang bersebelahan pada setiap putaran."),
    "Eksperimen": ("eksperimen", "Eksperimen Bubble Sort", "Bandingkan waktu versi iteratif dan rekursif pada berbagai ukuran masukan."),
    "Analisis": ("analisis", "Analisis running time", "Baca hasil pengukuran dan unduh grafik untuk laporan."),
}

@ui.page("/")
async def dashboard():
    ui.colors(primary="#9250b0", secondary="#126f76", negative="#a33746")
    ui.add_head_html('<link rel="stylesheet" href="/fonts/nunito.css">')
    ui.add_css(HERE / "tampilan.css")
    ledger = Ledger()
    history = {}
    screen = "Home"
    nav_buttons = {}
    with ui.element("div").classes("app-shell"):
        with ui.element("aside").classes("sidebar"):
            ui.label("Finance Tracker").classes("brand")
            nav = ui.element("nav").props('aria-label="Menu utama"')
            with ui.row().classes("profile"):
                ui.element("img").props('src=/art/profil.png alt="" width=38 height=38')
                ui.label("J")
        main = ui.element("main").classes("work-area")

    def show(name):
        nonlocal screen
        screen = name
        ui.run_javascript(f"sessionStorage.setItem('finance-screen', {json.dumps(name)})")
        main.clear()
        for label, button in nav_buttons.items():
            button.classes(add="selected" if name == label else None,
                        remove="selected" if name != label else None)
        main.props(f'data-screen={PAGES[name][0]}')
        with main:
            with ui.row().classes("page-head"):
                with ui.column().classes("title-group"):
                    ui.label(PAGES[name][1]).props('role=heading aria-level=1').classes("page-title")
                    ui.label(PAGES[name][2]).classes("muted")
                header_tools = ui.row().classes("header-tools")
                if name in ("Lihat langkah", "Eksperimen"):
                    with header_tools:
                        ui.label("Pengukuran Python" if name == "Lihat langkah" else "Python · perf_counter_ns()").classes("timing-source")
                if name in ("Beranda", "Catat pengeluaran"):
                    with header_tools:
                        ui.button("Catat pengeluaran", icon="img:/art/tambah.svg", color=None, on_click=lambda: transaction_dialog(ledger, refresh)).classes("add-btn")
            if name == "Beranda":
                income, expense = ledger.totals("income"), ledger.totals("expense")
                with ui.element("section").classes("balance"):
                    with ui.column().classes("balance-copy"):
                        ui.label("Current Balance")
                        ui.label(rupiah(income - expense)).classes("balance-amount")
                        ui.label(f"{len(ledger.transactions)} transaksi tercatat").classes("balance-note")
                    with ui.row().classes("balance-side"):
                        ui.element("img").props('src=/mascot.svg alt="" width=69 height=87')
                        with ui.column().classes("savings-score"):
                            ui.label("Savings Score")
                            ui.label(f"{(income-expense)/income:.0%}" if income else "—").classes("score-value")
                months = ledger.months()
                latest = months[0] if months else ""
                budget_limits = {b["category"]: b["limit"] for b in ledger.budgets}
                spent = sum(r["amount"] for r in ledger.transactions if r["type"] == "expense"
                            and r["category"] in budget_limits and r["date"].startswith(latest))
                with ui.element("div").classes("metric-grid"):
                    metric("Total Income", rupiah(income), "Total pemasukan kamu", "pemasukan")
                    metric("Total Expense", rupiah(expense), f"{sum(r['type'] == 'expense' for r in ledger.transactions)} transaksi pengeluaran", "pengeluaran")
                    metric("Remaining Budget", rupiah(sum(budget_limits.values()) - spent), latest, "anggaran")
                transactions(ledger, refresh)
            elif name == "Catat pengeluaran":
                income, expense = ledger.totals("income"), ledger.totals("expense")
                with ui.element("div").classes("metric-grid"):
                    metric("Money In", rupiah(income), "Money In", "pemasukan")
                    metric("Money Out", rupiah(expense), f"{sum(r['type'] == 'expense' for r in ledger.transactions)} transaksi pengeluaran", "pengeluaran")
                    metric("Net Balance", rupiah(income - expense), "Net Worth", "saldo")
                transactions(ledger, refresh)
            elif name == "Budget Planner":
                budget_page(ledger, refresh, header_tools)
            elif name == "Financial Analytics":
                finance_page(ledger, header_tools)
            elif name == "Lihat langkah":
                lab_page(ledger)
            elif name == "Eksperimen":
                benchmark_page(history, show)
            elif name == "Analisis":
                analysis_page(history, show, header_tools)

    def refresh():
        show(screen)

    with main:
        ui.label("Memuat catatan transaksi…")
    await ui.context.client.connected()
    try:
        await ledger.load()
    except Exception:
        main.clear()
        with main:
            ui.label("Catatan browser gagal dibaca. Periksa izin penyimpanan atau data Finance Tracker, lalu muat ulang.")
        return
    with nav:
        for name, (icon, _, _) in PAGES.items():
            btn = ui.button(color=None, on_click=lambda _, name=name: show(name)).props("flat no-caps align=left")
            with btn:
                ui.element("span").classes("nav-icon").style(f"--icon:url('/art/{icon}.svg')")
                ui.label(name)
            nav_buttons[name] = btn
    last_screen = await ui.run_javascript("sessionStorage.getItem('finance-screen')")
    show(last_screen if last_screen in PAGES else "Beranda")

if __name__ in {"__main__", "__mp_main__"}:
    parser = argparse.ArgumentParser(description="Finance Tracker | NiceGUI")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    ui.run(title="Finance Tracker · Tugas Besar AKA", language="id", host="127.0.0.1", port=args.port,
        favicon=HERE / "mascot.svg", reload=True, show=False,
        uvicorn_reload_dirs=str(HERE), uvicorn_reload_includes="*.py, *.css")
