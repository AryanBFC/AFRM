"""gui.py - Tkinter interface for AFRM (simulated data - not for operational use).

Run with:  python gui.py
This file only collects input, calls the existing modules and shows the outcome.
All calculation and validation stays in the other modules.
"""
import tkinter as tk
from tkinter import ttk

import form_controller
import main
import config

DEFAULTS = {   # the reference flight, so the window opens with a working example
    "distance_km": "1000", "alternate_km": "100", "tas_kph": "800",
    "wind_kph": "0", "burn_rate_kgph": "1800", "fuel_onboard_kg": "4000",
}

# (text colour, background colour). Colour is a secondary cue only:
# the status is always shown as a word as well.
STATUS_STYLE = {
    "SUFFICIENT": ("#1b5e20", "#c8e6c9"),
    "MARGINAL": ("#7a4100", "#ffe0b2"),
    "INSUFFICIENT": ("#b71c1c", "#ffcdd2"),
}
NEUTRAL = ("#333333", "#eeeeee")


class AfrmWindow:
    def __init__(self, root):
        self.root = root
        root.title(f"AFRM v{config.VERSION} - simulated data, not for operational use")
        self.vars = {}
        self.build_inputs()
        self.build_result()
        self.build_table()
        self.clear_result()

    # layout 
    def build_inputs(self):
        frame = ttk.LabelFrame(self.root, text="Flight inputs", padding=10)
        frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        for row, (key, label) in enumerate(form_controller.FIELDS):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=2)
            var = tk.StringVar(value=DEFAULTS[key])
            var.trace_add("write", self.on_edit)       # editing makes a result stale
            ttk.Entry(frame, textvariable=var, width=14).grid(row=row, column=1, padx=(10, 0))
            self.vars[key] = var

        buttons = ttk.Frame(frame)
        buttons.grid(row=len(form_controller.FIELDS), column=0, columnspan=2, pady=(10, 0))
        ttk.Button(buttons, text="Assess", command=self.on_assess).pack(side="left", padx=3)
        ttk.Button(buttons, text="Reset example", command=self.on_reset).pack(side="left", padx=3)
        ttk.Button(buttons, text="Load simulated flights",
                   command=self.on_load).pack(side="left", padx=3)

    def build_result(self):
        frame = ttk.LabelFrame(self.root, text="Result", padding=10)
        frame.grid(row=0, column=1, padx=(0, 10), pady=10, sticky="nsew")
        self.status_label = tk.Label(frame, width=34, font=("TkDefaultFont", 13, "bold"))
        self.status_label.pack(fill="x")
        self.detail = tk.Text(frame, width=44, height=12, font="TkFixedFont", state="disabled")
        self.detail.pack(pady=(8, 0))

    def build_table(self):
        frame = ttk.LabelFrame(self.root, text="Simulated flights", padding=10)
        frame.grid(row=1, column=0, columnspan=2, padx=10, pady=(0, 10), sticky="nsew")
        columns = ("flight", "onboard", "required", "margin", "range", "status")
        headings = ("Flight", "Onboard kg", "Required kg", "Margin kg", "Range km", "Status")
        self.table = ttk.Treeview(frame, columns=columns, show="headings", height=10)
        for column, heading in zip(columns, headings):
            self.table.heading(column, text=heading)
            self.table.column(column, width=110, anchor="center")
        self.table.pack(fill="both", expand=True)
        self.summary = ttk.Label(frame, wraplength=640,
                                 text="Press 'Load simulated flights' to show the seeded batch.")
        self.summary.pack(anchor="w", pady=(6, 0))

    # showing results
    def show_status(self, text, style):
        self.status_label.config(text=text, fg=style[0], bg=style[1])

    def set_detail(self, text):
        self.detail.config(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("end", text)
        self.detail.config(state="disabled")

    def clear_result(self):
        self.show_status("NO CURRENT RESULT - PRESS ASSESS", NEUTRAL)
        self.set_detail("")

    @staticmethod
    def format_result(r):
        b = r["breakdown"]
        return (
            f"Fuel on board : {r['onboard_kg']:.0f} kg\n"
            f"Required      : {r['required_kg']} kg\n"
            f"  Taxi        : {b['taxi_kg']:.1f}\n"
            f"  Trip        : {b['trip_kg']:.1f}\n"
            f"  Contingency : {b['contingency_kg']:.1f}\n"
            f"  Alternate   : {b['alternate_kg']:.1f}\n"
            f"  Final resv  : {b['reserve_kg']:.1f}\n"
            f"Margin        : {r['margin_kg']:+.0f} kg ({r['margin_pct']:+.1f}%)\n"
            f"Endurance     : {r['endurance_h']:.2f} h\n"
            f"Range         : {r['range_km']:.0f} km\n"
        )

    # events
    def on_edit(self, *args):
        self.clear_result()                # this is so it never leaves an out-of-date status on screen

    def on_reset(self):
        for key, var in self.vars.items():
            var.set(DEFAULTS[key])

    def on_assess(self):
        texts = {key: var.get() for key, var in self.vars.items()}
        result, errors = form_controller.assess_form(texts)
        if errors:
            self.show_status("CANNOT ASSESS", NEUTRAL)
            self.set_detail("Please fix:\n" + "\n".join("- " + e for e in errors))
            return
        self.show_status(result["status"], STATUS_STYLE[result["status"]])
        self.set_detail(self.format_result(result))

    def on_load(self):
        results, rejected = main.run()
        self.table.delete(*self.table.get_children())
        counts = {"SUFFICIENT": 0, "MARGINAL": 0, "INSUFFICIENT": 0}
        for r in results:
            counts[r["status"]] += 1
            self.table.insert("", "end", values=(
                r["flight_id"], f"{r['onboard_kg']:.0f}", r["required_kg"],
                f"{r['margin_kg']:.0f}", f"{r['range_km']:.0f}", r["status"]))
        text = (f"Assessed: {len(results)} | Sufficient: {counts['SUFFICIENT']} | "
                f"Marginal: {counts['MARGINAL']} | Insufficient: {counts['INSUFFICIENT']} | "
                f"Rejected: {len(rejected)}")
        for f, errors in rejected:
            text += f"\nREJECTED {f['flight_id']}: {'; '.join(errors)}"
        self.summary.config(text=text)


def run_gui():
    root = tk.Tk()
    AfrmWindow(root)
    root.mainloop()


if __name__ == "__main__":
    run_gui()
