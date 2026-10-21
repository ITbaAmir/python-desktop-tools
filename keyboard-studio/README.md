# Windows Keyboard Layout Studio

This app creates a **real Windows keyboard-layout source** instead of using a background keyboard hook.

## Your example

You can define:

- `H` → `ه`
- `Shift + H` → `ح`

Clicking a character key opens its editor immediately. Each key has four editable states:

- Normal
- Shift
- AltGr (Right Alt)
- Shift + AltGr

## No Python packages

Only Python's built-in Tkinter is used.

Run:

```powershell
python keyboard_layout_studio.py
```

or:

```powershell
py keyboard_layout_studio.py
```

## Workflow

1. Start the program.
2. Click a key.
3. Enter the character for Normal and Shift.
4. Optionally enter AltGr and Shift + AltGr.
5. Click **Save key**.
6. Click **Export .KLC**.
7. Open the `.KLC` in Microsoft Keyboard Layout Creator 1.4.
8. In MSKLC use **Project → Build DLL and Setup Package**.
9. Run the generated setup package.
10. Add/select the new layout in Windows.
11. Switch layouts with the normal Windows language/layout switch.

The Microsoft Keyboard Layout Creator is specifically intended for creating or modifying Windows keyboard layouts and packaging them for installation.

## Starter layout

The editor starts from a German QWERTZ-style layout and already demonstrates:

- `H` → `ه`
- `Shift + H` → `ح`

You can change every character key.

## Important distinction

This is now designed around a **Windows keyboard layout**, not the previous always-running keyboard-hook approach.

That means the target behavior is:

**German keyboard → Windows layout switch → your custom keyboard → switch back when needed.**

The physical keyboard does not change. The active Windows keyboard layout changes the characters produced by the physical keys.

## Files

- `keyboard_layout_studio.py` — editor
- `keyboard_layout.json` — starter project
- `README.md` — instructions

## Microsoft Keyboard Layout Creator

Microsoft currently provides Keyboard Layout Creator 1.4 from its official Download Center.

On some Windows 11 systems MSKLC can require compatibility/.NET setup. If MSKLC itself does not start, fix that installation first; this Python editor can still export the `.KLC` file.
