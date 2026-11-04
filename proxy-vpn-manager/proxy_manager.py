"""Windows Proxy & VPN Manager.

This first version only checks whether a proxy address can be reached.
It never changes Windows proxy settings. Later versions can add explicit
buttons for saving and restoring the user's original settings.
"""

import socket
import tkinter as tk
from tkinter import messagebox


def test_proxy():
    """Check whether the entered proxy address accepts a TCP connection."""
    host = host_entry.get().strip()
    port_text = port_entry.get().strip()

    if not host or not port_text:
        messagebox.showwarning("Missing details", "Enter both a proxy address and port.")
        return

    try:
        port = int(port_text)
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        messagebox.showwarning("Invalid port", "The port must be a number from 1 to 65535.")
        return

    status_label.config(text="Testing connection...", fg="#1f4e79")
    window.update_idletasks()

    try:
        with socket.create_connection((host, port), timeout=5):
            status_label.config(
                text="Connection reached. This does not prove that the proxy is safe or usable.",
                fg="#228b22",
            )
    except (OSError, socket.timeout) as error:
        status_label.config(text=f"Could not reach the address: {error}", fg="#b22222")


window = tk.Tk()
window.title("Proxy & VPN Manager")
window.resizable(False, False)
window.configure(padx=20, pady=20)

tk.Label(window, text="Proxy connection test", font=("Segoe UI", 14, "bold")).grid(
    row=0, column=0, columnspan=2, pady=(0, 12)
)

tk.Label(window, text="Proxy address:").grid(row=1, column=0, sticky="w", pady=4)
host_entry = tk.Entry(window, width=30)
host_entry.grid(row=1, column=1, pady=4)

tk.Label(window, text="Port:").grid(row=2, column=0, sticky="w", pady=4)
port_entry = tk.Entry(window, width=30)
port_entry.grid(row=2, column=1, pady=4)

tk.Button(window, text="Test connection", command=test_proxy).grid(
    row=3, column=0, columnspan=2, pady=(12, 8)
)

warning_text = (
    "Warning: Free public proxies are untrusted. HTTPS/TLS protects the connection "
    "to a website, but it does not make the proxy operator trustworthy."
)
tk.Label(window, text=warning_text, wraplength=410, justify="left", fg="#8b0000").grid(
    row=4, column=0, columnspan=2, sticky="w", pady=(4, 10)
)

status_label = tk.Label(window, text="Windows proxy settings will not be changed.", wraplength=410)
status_label.grid(row=5, column=0, columnspan=2, sticky="w")

window.mainloop()
