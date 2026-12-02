from .themes import DEFAULT_THEME, THEMES


def theme(request):
    current = request.COOKIES.get("theme", DEFAULT_THEME)
    if current not in THEMES:
        current = DEFAULT_THEME
    return {"current_theme": current, "themes": THEMES}
