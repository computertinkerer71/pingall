import os
import platform
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext


class MultiPingApp:

    def __init__(self, root):
        self.root = root
        self.root.title("Multi-Target IP Ping Tool")
        self.root.geometry("650x520")
        self.root.resizable(False, False)

        # Apply a clean theme
        self.style = ttk.Style()
        self.style.theme_use("clam")

        self.processes = []
        self.stop_event = threading.Event()

        self.create_widgets()

    def create_widgets(self):
        # Top Input Frame for up to 4 IPs
        input_frame = ttk.LabelFrame(
            self.root, text="Targets (Up to 4)", padding="10"
        )
        input_frame.pack(fill=tk.X, padx=10, pady=10)

        self.ip_entries = []
        default_ips = ["8.8.8.8", "1.1.1.1", "", ""]

        for i in range(4):
            row_frame = ttk.Frame(input_frame)
            row_frame.pack(fill=tk.X, pady=3)

            ttk.Label(row_frame, text=f"Target {i+1}:", width=8).pack(
                side=tk.LEFT
            )
            entry = ttk.Entry(row_frame, font=("Helvetica", 10))
            entry.insert(0, default_ips[i])
            entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            self.ip_entries.append(entry)

        # Control Frame (Continuous Checkbox, Start & Stop Buttons)
        control_frame = ttk.Frame(self.root, padding=(10, 0))
        control_frame.pack(fill=tk.X, padx=10, pady=5)

        self.continuous_var = tk.BooleanVar(value=False)
        self.continuous_chk = ttk.Checkbutton(
            control_frame,
            text="Continuous Ping",
            variable=self.continuous_var,
        )
        self.continuous_chk.pack(side=tk.LEFT)

        self.stop_btn = ttk.Button(
            control_frame,
            text="Stop",
            command=self.stop_ping,
            state=tk.DISABLED,
        )
        self.stop_btn.pack(side=tk.RIGHT, padx=(5, 0))

        self.ping_btn = ttk.Button(
            control_frame, text="Start Ping", command=self.start_ping_thread
        )
        self.ping_btn.pack(side=tk.RIGHT)

        # Status Label
        self.status_label = ttk.Label(
            self.root,
            text="Ready",
            font=("Helvetica", 9, "italic"),
            foreground="gray",
        )
        self.status_label.pack(anchor=tk.W, padx=15, pady=(5, 5))

        # Output Text Area
        output_frame = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        output_frame.pack(fill=tk.BOTH, expand=True)

        self.output_text = scrolledtext.ScrolledText(
            output_frame,
            wrap=tk.WORD,
            font=("Consolas", 9),
            bg="#1e1e1e",
            fg="#d4d4d4",
            insertbackground="white",
        )
        self.output_text.pack(fill=tk.BOTH, expand=True)

    def start_ping_thread(self):
        # Collect non-empty targets
        targets = [e.get().strip() for e in self.ip_entries if e.get().strip()]
        if not targets:
            self.append_output(
                "Please enter at least one valid IP address or domain.\n"
            )
            return

        # Reset states
        self.output_text.delete(1.0, tk.END)
        self.stop_event.clear()
        self.processes = []

        # Toggle button states
        self.ping_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_label.config(
            text=f"Pinging {len(targets)} target(s)...", foreground="blue"
        )

        is_continuous = self.continuous_var.get()

        # Start master thread to handle multi-target execution
        master_thread = threading.Thread(
            target=self.run_all_pings, args=(targets, is_continuous)
        )
        master_thread.daemon = True
        master_thread.start()

    def run_all_pings(self, targets, is_continuous):
        threads = []
        for target in targets:
            t = threading.Thread(
                target=self.run_single_ping, args=(target, is_continuous)
            )
            t.daemon = True
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        # Update final status unless manually stopped
        if not self.stop_event.is_set():
            self.set_status("All pings completed.", "green")
        else:
            self.set_status("Ping stopped by user.", "orange")

        self.root.after(
            0,
            lambda: (
                self.ping_btn.config(state=tk.NORMAL),
                self.stop_btn.config(state=tk.DISABLED),
            ),
        )

    def run_single_ping(self, target, is_continuous):
        is_win = platform.system().lower() == "windows"

        if is_continuous:
            command = ["ping", "-t", target] if is_win else ["ping", target]
        else:
            command = (
                ["ping", "-n", "4", target]
                if is_win
                else ["ping", "-c", "4", target]
            )

        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                shell=is_win,
            )
            self.processes.append(process)

            for line in process.stdout:
                if self.stop_event.is_set():
                    break
                self.append_output(f"[{target}] {line}")

            process.wait()
        except Exception as e:
            self.append_output(f"[{target}] Error: {e}\n")

    def stop_ping(self):
        self.stop_event.set()
        for p in self.processes:
            try:
                p.terminate()
            except Exception:
                pass
        self.set_status("Stopping pings...", "orange")

    def append_output(self, text):
        def _update():
            self.output_text.insert(tk.END, text)
            self.output_text.see(tk.END)

        self.root.after(0, _update)

    def set_status(self, text, color):
        self.root.after(
            0, lambda: self.status_label.config(text=text, foreground=color)
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = MultiPingApp(root)
    root.mainloop()