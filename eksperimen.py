import asyncio
import base64
import csv
import io
from random import Random

from nicegui import ui

from keuangan import metric
from algoritma import ALGORITHMS, CASES, MAX_SIZE, MODES, SORTS, Step, benchmark, measure

PALETTE = ["#693da3", "#007994", "#ae4872", "#556c33", "#b45217", "#394d89"]


def results_table(rows):
    columns = [
        ("case", "Skenario"),
        ("n", "Ukuran n"),
        ("Iterative", "Iteratif (ms)"),
        ("Recursive", "Rekursif (ms)"),
        ("diff", "Selisih (ms)"),
        ("ratio", "Rasio")
    ]

    formatted = [
        {
            **row,
            "key": f"{row['case']}-{row['n']}",
            **{k: f"{row[k]:.6f}" if k in row else "—" for k in ALGORITHMS}
        }
        for row in rows
    ]

    for item, original in zip(formatted, rows):
        it = original.get("Iterative")
        rec = original.get("Recursive")

        item["diff"] = (
            f"{rec-it:+.6f}" if it is not None and rec is not None else "—"
        )
        item["ratio"] = (
            f"{rec/it:.2f}×" if it is not None and it != 0 and rec is not None else "—"
        )

    return ui.table(
        columns=[dict(name=k, field=k, label=v, align="left") for k, v in columns],
        rows=formatted,
        row_key="key",
        pagination=12
    ).classes("data-table").props("flat")


def benchmark_page(history, go):
    def section(number, title, hint):
        with ui.row().classes("bench-heading"):
            ui.label(str(number)).classes("step-number")
            with ui.column().classes("title-group"):
                ui.label(title).classes("section-title")
                ui.label(hint).classes("metric-note")

    with ui.element("div").classes("benchmark-grid"):
        with ui.card().classes("panel bench-setup") as controls:
            section(1, "Pilih skenario", "Susunan data sebelum pengurutan")
            case = ui.radio({
                "Ascending": "Terurut\nBest case\nΘ(n)",
                "Random": "Acak\nAverage case\nΘ(n²)",
                "Descending": "Terbalik\nWorst case\nΘ(n²)"
            }, value="Ascending").props("inline").classes("case-select")
            section(2, "Ukuran masukan", "Pilih satu atau beberapa nilai n")
            boxes = {}
            with ui.row().classes("size-choices") as size_choices:
                def add_box(n, selected):
                    boxes[n] = ui.checkbox(str(n), value=selected).props("dense").classes("size-option")
                for n in [1, 10, 20, 30, 50, 100, 200, 500, 1000]:
                    add_box(n, n in (10, 50, 100, 200))
            with ui.row().classes("filters custom-size"):
                custom = ui.number("Ukuran khusus (1–1000)", min=1, max=MAX_SIZE, step=1, value=100)
                def add_size():
                    n = custom.value
                    if n is None or not 1 <= n <= MAX_SIZE or not float(n).is_integer():
                        ui.notify("Gunakan bilangan bulat dari 1 sampai 1000.", type="warning")
                        return
                    n = int(n)
                    if n in boxes:
                        boxes[n].value = True
                    else:
                        with size_choices:
                            add_box(n, True)
                add = ui.button("Tambah ukuran", on_click=add_size).props("outline")
            section(3, "Pilih algoritma", "Kedua versi menerima salinan data yang sama")
            mode = ui.toggle(list(MODES), value="Compare Both").props("unelevated").classes("segment")
        run_panel = ui.card().classes("panel run-panel")
    with run_panel:
        run_title = ui.label("Siap mengukur?").classes("section-title")
        ui.element("img").props('src=/art/siap.svg alt="" width=63 height=80')
        ui.label("Satu pemanasan dan lima pengukuran per algoritma, dengan salinan masukan yang sama.").classes("muted")
        with ui.column().classes("run-summary"):
            ui.label().bind_text_from(case, "value", backward=lambda v: f"Skenario · {v}")
            ui.label().bind_text_from(mode, "value", backward=lambda v: f"Algoritma · {v}")
        stop = False
        busy = False

        def cancel():
            nonlocal stop
            stop = True
            status.set_text("Menghentikan setelah ukuran yang sedang diuji…")

        async def run():
            nonlocal stop, busy
            if busy:
                return
            selected = sorted(n for n, box in boxes.items() if box.value)
            if not selected:
                ui.notify("Pilih minimal satu ukuran masukan.", type="warning")
                return
            busy, stop = True, False
            run_title.set_text("Sedang mengukur")
            kind, selection = case.value, mode.value
            inputs = (case, mode, custom, *boxes.values(), add, start)
            for field in inputs:
                field.disable()
            cancel_btn.set_visibility(True)
            progress.set_value(0)
            try:
                for index, n in enumerate(selected, 1):
                    if stop or controls.is_deleted:
                        break
                    status.set_text(f"Mengukur n = {n} ({index}/{len(selected)})")
                    row = await asyncio.to_thread(benchmark, n, kind, selection)
                    if controls.is_deleted:
                        break
                    history[(kind, n)] = row
                    progress.set_value(index / len(selected))
                    result.refresh()
                if not controls.is_deleted:
                    run_title.set_text("Dihentikan" if stop else "Pengukuran selesai")
                    status.set_text("Eksperimen dihentikan." if stop else "Selesai. Semua hasil pengurutan sesuai urutan acuan.")
            except Exception as exc:
                if not controls.is_deleted:
                    run_title.set_text("Pengukuran gagal")
                    status.set_text(f"Pengukuran gagal: {exc}")
            finally:
                busy = False
                if not controls.is_deleted:
                    for field in inputs:
                        field.enable()
                    cancel_btn.set_visibility(False)

        with ui.row():
            start = ui.button("Jalankan benchmark", icon="play_arrow", on_click=run)
            cancel_btn = ui.button("Hentikan", on_click=cancel).props("outline")
            cancel_btn.set_visibility(False)
        status = ui.label("Siap mengukur.")
        progress = ui.linear_progress(0, color="positive", show_value=False).classes("w-full")
    @ui.refreshable
    def result():
        if history:
            with ui.card().classes("panel"):
                with ui.row().classes("section-head"):
                    ui.label("Hasil eksperimen").classes("section-title")
                    ui.button("Lihat grafik", on_click=lambda: go("Analisis")).props("outline")
                results_table(sorted(history.values(), key=lambda r: (r["case"], r["n"])))
    result()

def analysis_page(history, go, header_tools):
    if not history:
        with ui.card().classes("panel empty-state"):
            ui.element("img").props('src=/art/kosong.svg alt="" width=95 height=120')
            ui.label("Belum ada hasil pengukuran.").classes("section-title")
            ui.button("Buka eksperimen", on_click=lambda: go("Eksperimen"))
        return
    rows = sorted(history.values(), key=lambda r: (r["case"], r["n"]))
    summary = ui.element("div").classes("metric-grid analytics-summary")
    graph = ui.card().classes("panel analysis-plot")
    with graph, ui.row().classes("section-head"):
        choice = ui.toggle(["Running time", "Perbandingan kasus", "Skala log-log", "Rasio waktu"],
                        value="Running time").classes("segment").props("unelevated")
        scenario = ui.select(["All", *CASES], value="All", label="Filter skenario").props("dense outlined")
    with graph:
        chart_area = ui.column().classes("w-full")
    bottom = ui.element("div").classes("analysis-bottom")

    @ui.refreshable
    def charts():
        visible = [r for r in rows if scenario.value in ("All", r["case"])]
        for container in (summary, chart_area, bottom, header_tools):
            container.clear()
        if not visible:
            with chart_area:
                ui.label("Belum ada pengukuran untuk skenario ini.")
            return
        last = max(visible, key=lambda r: r["n"])
        it, rec = last.get("Iterative"), last.get("Recursive")
        with summary:
            note = f"n = {last['n']} · {last['case']}"
            metric("Waktu iteratif", f"{it:.3f} ms" if it is not None else "—", note)
            metric("Waktu rekursif", f"{rec:.3f} ms" if rec is not None else "—", note)
            metric("Selisih waktu", f"{rec-it:+.3f} ms" if None not in (it, rec) else "—", note)
            metric("Rekursif / iteratif", f"{rec/it:.2f}×" if it and rec is not None else "—", note)
        kind = choice.value
        bar = kind == "Perbandingan kasus"
        ratio = kind == "Rasio waktu"
        log = kind == "Skala log-log"
        axis = "log" if log else "value"
        sizes = sorted({r["n"] for r in visible})
        series = []
        for case in CASES:
            case_rows = [r for r in visible if r["case"] == case]
            if not case_rows:
                continue
            if ratio:
                points = [[r["n"], r["Recursive"] / r["Iterative"]] for r in case_rows
            if r.get("Iterative", 0) > 0 and "Recursive" in r]
                if points:
                    series.append(dict(name=case, type="line", data=points))
                continue
            for algo in ALGORITHMS:
                by_n = {r["n"]: r[algo] for r in case_rows if algo in r and (not log or r[algo] > 0)}
                if by_n:
                    values = [by_n.get(n) for n in sizes] if bar else list(map(list, by_n.items()))
                    series.append(dict(name=f"{algo} · {case}", type="bar" if bar else "line", data=values,
                                       **({"lineStyle": {"type": "dashed"}} if algo == "Recursive" and not bar else {})))
        with chart_area:
            if series:
                options = {
                    "textStyle": {"fontFamily": "Nunito"},
                    "color": PALETTE, "animation": False, "tooltip": {"trigger": "axis"},
                    "legend": {"type": "scroll", "bottom": 0},
                    "grid": {"containLabel": True, "left": 15, "right": 28, "bottom": 66, "top": 50},
                    "xAxis": {"type": "category" if bar else axis, "name": "Ukuran masukan (n)",
                            "nameLocation": "middle", "nameGap": 30},
                    "yAxis": {"type": axis, "name": "Rekursif / iteratif" if ratio else "Waktu (ms)",
                            "nameLocation": "end", "nameTextStyle": {"align": "left"}},
                    "series": series,
                }
                if bar:
                    options["xAxis"]["data"] = sizes
                chart = ui.echart(options).classes("chart")
                async def png():
                    url = await chart.run_chart_method("getDataURL", {"type": "png", "pixelRatio": 2,
                                                                    "backgroundColor": "#ffffff"})
                    ui.download(base64.b64decode(url.split(",", 1)[1]), "finance-tracker-grafik.png")
                with header_tools:
                    ui.button("Unduh grafik PNG", icon="download", on_click=png).props("flat").classes("export-btn")
            else:
                ui.label("Jalankan kedua algoritma pada ukuran dan skenario yang sama untuk melihat rasio.")
        with bottom, ui.card().classes("panel"):
            ui.label("Tabel perbandingan").classes("section-title")
            results_table(visible)
            def download_csv():
                out = io.StringIO()
                writer = csv.writer(out)
                writer.writerow(["Skenario", "n", "Iteratif (ms)", "Rekursif (ms)"])
                writer.writerows([r["case"], r["n"], *(r.get(k, "") for k in ALGORITHMS)] for r in visible)
                ui.download(out.getvalue().encode("utf-8-sig"), "finance-tracker-benchmark.csv")
            with header_tools:
                ui.button("Unduh tabel CSV", icon="download", on_click=download_csv).props("flat").classes("export-btn")
        with bottom, ui.card().classes("panel theory"):
            ui.label("Kompleksitas Bubble Sort").classes("section-title")
            for case, complexity, reason in (("Best case", "Θ(n)", "Satu lintasan tanpa pertukaran."),
                                            ("Average case", "Θ(n²)", "Data acak membutuhkan beberapa lintasan."),
                                            ("Worst case", "Θ(n²)", "Data terbalik membutuhkan semua lintasan.")):
                with ui.row().classes("section-head"):
                    ui.label(case).classes("metric-label")
                    ui.label(complexity)
                ui.label(reason).classes("metric-note")
            ui.label("Versi iteratif memakai ruang bantu Θ(1). Pada kasus terburuk, versi rekursif menyimpan Θ(n) frame pemanggilan. Pengukuran mengecualikan pembuatan data, penyalinan, animasi, dan pemeriksaan hasil.")
    choice.on_value_change(charts.refresh)
    scenario.on_value_change(charts.refresh)
    charts()

def lab_page(ledger):
    with ui.element("div").classes("lab-layout"):
        with ui.card().classes("panel lab-setup"):
            ui.label("Pengaturan eksperimen").classes("section-title")
            ui.label("Sumber data")
            has_expense = any(r["type"] == "expense" for r in ledger.transactions)
            source = ui.radio(["Transaksi pengeluaran", "Simulasi"], value="Transaksi pengeluaran" if has_expense else "Simulasi").classes("source-select")
            size = ui.number("Jumlah nilai (1–30)", value=12, min=1, max=30, step=1).props("dense")
            ui.label("Algoritma")
            mode = ui.toggle(list(MODES), value="Compare Both").props("unelevated").classes("segment vertical")
            ui.label("Urutan")
            order = ui.toggle(["Ascending", "Descending"], value="Ascending").props("unelevated").classes("segment")
            speed = ui.select({0.15: "Cepat", 0.45: "Sedang", 0.9: "Lambat"}, value=0.45, label="Kecepatan").props("dense")
        with ui.column().classes("lab-output"):
            with ui.card().classes("panel visualizer") as visualizer:
                with ui.row().classes("section-head"):
                    ui.label("Visualisasi pengurutan").classes("section-title")
                    status = ui.label("Ready").classes("sort-status")
                ui.label("Nominal dalam rupiah").classes("metric-note")
                plot = ui.echart({"textStyle": {"fontFamily": "Nunito"}, "animation": False, "tooltip": {"trigger": "axis"},
                                "grid": {"left": 25, "right": 25, "top": 30, "bottom": 28},
                                "xAxis": {"type": "category", "data": []}, "yAxis": {"type": "value", "show": False},
                                "series": [{"type": "bar", "barMaxWidth": 44, "data": []}]}).classes("chart")
                stats = ui.label().classes("sort-callout")
                timing = ui.label().classes("metric-note")
            counters = []
            with ui.element("div").classes("sort-counters"):
                for label in ("Perbandingan", "Pertukaran", "Putaran", "Progres"):
                    with ui.card().classes("panel"):
                        ui.label(label).classes("metric-note")
                        counters.append(ui.label("0").classes("section-title"))
            with ui.element("div").classes("sort-theory"):
                for name, note in (("Iteratif", "Perulangan per lintasan · Ruang bantu O(1)"),
                                ("Rekursif", "Pemanggilan per lintasan · Stack O(n)")):
                    with ui.card().classes("panel"):
                        ui.label(f"Bubble Sort {name}").classes("section-title")
                        ui.label(note).classes("metric-note")
    with visualizer:
        steps = []
        index = 0

        def paint(frame):
            plot.style(f"max-width: {max(180, len(frame.values) * 52 + 50)}px")
            plot.options["xAxis"]["data"] = list(range(1, len(frame.values) + 1))
            plot.options["series"][0]["data"] = [
                dict(value=v, label={"show": len(frame.values) <= 12, "position": "top", "formatter": f"{v/1000:g}k"},
                    itemStyle={"borderRadius": [5, 5, 0, 0], "color": "#ff8a83" if frame.pair >= 0 and i in (frame.pair, frame.pair+1) else "#8766ce"})
                for i, v in enumerate(frame.values)]
            plot.update()
            status.set_text(frame.action)
            progress = round(index * 100 / (len(steps) - 1)) if len(steps) > 1 else 0
            for label, value in zip(counters, (frame.comparisons, frame.swaps, frame.turn, f"{progress}%")):
                label.set_text(str(value))
            pair = frame.pair
            stats.set_text(f"{frame.action} · {frame.values[pair]:,} dan {frame.values[pair+1]:,}".replace(",", ".")
                        if pair >= 0 else frame.action)

        def data():
            n = size.value
            if n is None or not 1 <= n <= 30 or not float(n).is_integer():
                return []
            if source.value == "Transaksi pengeluaran":
                return [r["amount"] for r in ledger.transactions if r["type"] == "expense"][:int(n)]
            rng = Random(42)
            return [rng.randrange(10, 100) * 1000 for _ in range(int(n))]

        def reset():
            nonlocal steps, index
            timer.deactivate()
            steps, index = [], 0
            values = data()
            title = "Ready" if values else "Check size or add expense transactions"
            paint(Step(values, -1, 0, 0, 0, title))
            timing.set_text("")
            pause.disable()
            advance.disable()
            start.set_enabled(bool(values))
            pause.set_text("Jeda")

        def tick():
            nonlocal index
            if index + 1 >= len(steps):
                return
            index += 1
            paint(steps[index])
            if index == len(steps) - 1:
                timer.deactivate()
                pause.disable()
                advance.disable()
                start.enable()
                final = steps[-1]
                with ui.dialog() as dialog, ui.card().classes("form-card sort-result"):
                    ui.element("img").props('src=/art/selesai.svg alt="" width=86 height=100')
                    ui.label("Sorting complete!").classes("page-title")
                    ui.label(f"{mode.value} · {order.value}").classes("muted")
                    with ui.row().classes("sorted-values"):
                        for v in final.values:
                            ui.label(f"{v:,}".replace(",", "."))
                    with ui.element("div").classes("sort-counters"):
                        for label, value in (("Lowest", min(final.values)), ("Maximum", max(final.values)),
                                            ("Comparisons", final.comparisons), ("Swaps", final.swaps)):
                            metric(label, f"{value:,}".replace(",", "."))
                    ui.label(timing.text).classes("sort-callout")
                    ui.button("Keep exploring", on_click=dialog.close)
                dialog.on("hide", dialog.delete)
                dialog.open()

        def play():
            nonlocal steps, index
            reset()
            values = data()
            if not values:
                return
            desc = order.value == "Descending"
            times = []
            for name, sort in SORTS.items():
                if mode.value in ("Compare Both", name):
                    sample = values.copy()
                    trace = [] if not steps else None
                    sort(sample, desc, trace)
                    if trace is not None:
                        end = trace[-1] if trace else Step(sample, -1, 0, 0, 0, "Ready")
                        steps = [Step(values, -1, 0, 0, 0, "Start"), *trace,
                                Step(sample, -1, end.turn, end.comparisons, end.swaps, "Done")]
                    ms = measure(sort, values, sorted(values, reverse=desc), desc)
                    times.append(f"{name} {ms:.6f} ms")
            timing.set_text(" · ".join(times))
            paint(steps[index])
            start.disable()
            pause.enable()
            timer.activate()

        def toggle():
            if timer.active:
                timer.deactivate()
                pause.set_text("Lanjutkan")
                advance.enable()
            else:
                timer.activate()
                pause.set_text("Jeda")
                advance.disable()

        timer = ui.timer(speed.value, tick, active=False)
        with ui.row():
            start = ui.button("Mulai pengurutan", icon="play_arrow", on_click=play)
            pause = ui.button("Jeda", on_click=toggle).props("outline")
            advance = ui.button("Langkah berikutnya", on_click=tick).props("outline")
            ui.button("Reset", on_click=reset).props("flat")
        for field in (source, size, mode, order):
            field.on_value_change(reset)
        def change_speed(e):
            timer.interval = e.value
        speed.on_value_change(change_speed)
        reset()
