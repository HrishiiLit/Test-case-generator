"""Centralized UI design system: color tokens, typography, spacing, and radii."""
import sys
import customtkinter as ctk

# Layout & Geometry Constants
RADIUS_CARD = 10
RADIUS_CONTROL = 8
RADIUS_BADGE = 6

PAD_PAGE_X = 28
PAD_CARD = 16

# Font families chosen per OS for clean developer-tool legibility
_UI_FONT_FAMILY = "Segoe UI" if sys.platform == "win32" else ("SF Pro Text" if sys.platform == "darwin" else "Inter")
_MONO_FONT_FAMILY = "Consolas" if sys.platform == "win32" else ("Menlo" if sys.platform == "darwin" else "JetBrains Mono")


# Semantic color pairs: (Light Mode, Dark Mode)
PALETTE = {
    # Window & Surface Hierarchy
    "bg_app": ("#F1F5F9", "#0B1120"),
    "bg_topbar": ("#FFFFFF", "#0F172A"),
    "bg_surface": ("#FFFFFF", "#111827"),
    "bg_card": ("#FFFFFF", "#162032"),
    "bg_elevated": ("#F8FAFC", "#1E293B"),
    "bg_muted": ("#E2E8F0", "#1E293B"),
    "bg_terminal": ("#F8FAFC", "#090D16"),

    # Borders & Dividers
    "border": ("#CBD5E1", "#283548"),
    "border_subtle": ("#E2E8F0", "#1E293B"),
    "border_hover": ("#94A3B8", "#475569"),
    "border_active": ("#2563EB", "#3B82F6"),

    # Text Hierarchy (WCAG AA compliant contrast on surfaces)
    "text_primary": ("#0F172A", "#F8FAFC"),
    "text_secondary": ("#475569", "#94A3B8"),
    "text_muted": ("#64748B", "#64748B"),

    # Brand / Primary Action (Indigo-Blue)
    "primary": ("#2563EB", "#2563EB"),
    "primary_hover": ("#1D4ED8", "#1D4ED8"),
    "primary_soft": ("#DBEAFE", "#172554"),
    "primary_text": ("#1D4ED8", "#60A5FA"),

    # Execute / Success (Emerald)
    "success": ("#16A34A", "#16A34A"),
    "success_hover": ("#15803D", "#15803D"),
    "success_soft": ("#DCFCE7", "#052E16"),
    "success_text": ("#15803D", "#4ADE80"),
    "success_border": ("#86EFAC", "#166534"),

    # Warning / Partial (Amber)
    "warning": ("#D97706", "#D97706"),
    "warning_hover": ("#B45309", "#B45309"),
    "warning_soft": ("#FEF3C7", "#451A03"),
    "warning_text": ("#B45309", "#FBBF24"),

    # Danger / Error / Stop (Rose-Red)
    "danger": ("#DC2626", "#DC2626"),
    "danger_hover": ("#B91C1C", "#B91C1C"),
    "danger_soft": ("#FEE2E2", "#450A0A"),
    "danger_text": ("#DC2626", "#F87171"),
    "danger_border": ("#FCA5A5", "#7F1D1D"),

    # Running / Info (Sky-Blue)
    "info": ("#0284C7", "#0284C7"),
    "info_soft": ("#E0F2FE", "#0C4A6E"),
    "info_text": ("#0369A1", "#38BDF8"),

    # Neutral Ghost Controls
    "btn_ghost_hover": ("#E2E8F0", "#1E293B"),
    "on_accent": ("#FFFFFF", "#FFFFFF"),
}


def font_title() -> ctk.CTkFont:
    return ctk.CTkFont(family=_UI_FONT_FAMILY, size=21, weight="bold")


def font_heading() -> ctk.CTkFont:
    return ctk.CTkFont(family=_UI_FONT_FAMILY, size=15, weight="bold")


def font_subheading() -> ctk.CTkFont:
    return ctk.CTkFont(family=_UI_FONT_FAMILY, size=13, weight="bold")


def font_body() -> ctk.CTkFont:
    return ctk.CTkFont(family=_UI_FONT_FAMILY, size=12)


def font_caption() -> ctk.CTkFont:
    return ctk.CTkFont(family=_UI_FONT_FAMILY, size=11)


def font_badge() -> ctk.CTkFont:
    return ctk.CTkFont(family=_UI_FONT_FAMILY, size=10, weight="bold")


def font_mono(size: int = 12) -> ctk.CTkFont:
    return ctk.CTkFont(family=_MONO_FONT_FAMILY, size=size)


def make_badge_colors(kind: str):
    """Return (text_color, fg_color) tuple pair for status pills."""
    mapping = {
        "success": (PALETTE["success_text"], PALETTE["success_soft"]),
        "warning": (PALETTE["warning_text"], PALETTE["warning_soft"]),
        "danger": (PALETTE["danger_text"], PALETTE["danger_soft"]),
        "error": (PALETTE["danger_text"], PALETTE["danger_soft"]),
        "info": (PALETTE["primary_text"], PALETTE["primary_soft"]),
        "running": (PALETTE["info_text"], PALETTE["info_soft"]),
        "neutral": (PALETTE["text_secondary"], PALETTE["bg_muted"]),
    }
    return mapping.get(kind, mapping["neutral"])


def bind_double_click(widget, callback):
    """Bind left double-click on a card and its non-button descendants."""
    def _on_double_click(_event=None):
        callback()
        return "break"

    def _walk(node):
        if isinstance(node, ctk.CTkButton):
            return
        if isinstance(node, (ctk.CTkFrame, ctk.CTkLabel)):
            try:
                node.configure(cursor="hand2")
            except Exception:
                pass
        try:
            node.bind("<Double-Button-1>", _on_double_click, add="+")
        except Exception:
            pass
        for child in node.winfo_children():
            _walk(child)

    _walk(widget)
