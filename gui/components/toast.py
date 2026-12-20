"""Floating toast notification widget for CustomTkinter."""
import customtkinter as ctk

from gui.theme import PALETTE, RADIUS_CONTROL, font_body


class ToastNotification:
    """Shows a non-blocking toast message overlay on a parent window."""

    _active_toast = None

    @classmethod
    def show(
        cls,
        parent: ctk.CTk,
        message: str,
        kind: str = "success",  # "success", "info", "warning", "error"
        duration_ms: int = 3000,
    ):
        def _render():
            try:
                if not parent.winfo_exists():
                    return
            except Exception:
                return

            # Dismiss existing toast if any
            try:
                if cls._active_toast and cls._active_toast.winfo_exists():
                    cls._active_toast.destroy()
            except Exception:
                pass
            cls._active_toast = None

            styles = {
                "success": (PALETTE["success"], PALETTE["success_border"], "✓"),
                "info": (PALETTE["primary"], PALETTE["border_active"], "i"),
                "warning": (PALETTE["warning"], PALETTE["warning"], "!"),
                "error": (PALETTE["danger"], PALETTE["danger_border"], "✕"),
            }
            bg_color, border_color, icon = styles.get(kind, styles["info"])

            try:
                toast = ctk.CTkFrame(
                    parent,
                    fg_color=bg_color,
                    corner_radius=RADIUS_CONTROL,
                    border_width=1,
                    border_color=border_color,
                )
                cls._active_toast = toast

                label = ctk.CTkLabel(
                    toast,
                    text=f"  {icon}   {message}  ",
                    font=font_body(),
                    text_color=PALETTE["on_accent"],
                )
                label.pack(padx=16, pady=9)

                # Place toast at bottom center of parent
                toast.place(relx=0.5, rely=0.93, anchor="center")

                def _fade_out():
                    try:
                        if toast.winfo_exists():
                            toast.destroy()
                            if cls._active_toast == toast:
                                cls._active_toast = None
                    except Exception:
                        pass

                parent.after(duration_ms, _fade_out)
            except Exception:
                pass

        try:
            parent.after(0, _render)
        except Exception:
            pass
