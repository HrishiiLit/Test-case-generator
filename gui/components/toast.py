"""Floating toast notification widget for CustomTkinter."""
import customtkinter as ctk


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
        # Dismiss existing toast if any
        if cls._active_toast and cls._active_toast.winfo_exists():
            cls._active_toast.destroy()
            cls._active_toast = None

        colors = {
            "success": ("#107C41", "#1E4620"),
            "info": ("#0078D4", "#103C60"),
            "warning": ("#D83B01", "#5C2B10"),
            "error": ("#C42B1C", "#501B15"),
        }
        bg_color, border_color = colors.get(kind, colors["info"])

        icons = {
            "success": "✓",
            "info": "ℹ",
            "warning": "⚠",
            "error": "✕",
        }
        icon = icons.get(kind, "ℹ")

        toast = ctk.CTkFrame(
            parent,
            fg_color=bg_color,
            corner_radius=8,
            border_width=1,
            border_color=border_color,
        )
        cls._active_toast = toast

        label = ctk.CTkLabel(
            toast,
            text=f"  {icon}  {message}  ",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#FFFFFF",
        )
        label.pack(padx=16, pady=8)

        # Place toast at bottom center of parent
        toast.place(relx=0.5, rely=0.92, anchor="center")

        def _fade_out():
            if toast.winfo_exists():
                toast.destroy()
                if cls._active_toast == toast:
                    cls._active_toast = None

        parent.after(duration_ms, _fade_out)
