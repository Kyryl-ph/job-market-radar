import re, html

_BLOQUE = re.compile(r"(?i)</?(p|div|br|li|ul|ol|h[1-6]|tr|table|section|article|header|footer)\b[^>]*>")
_TAG = re.compile(r"<[^>]+>")
_SCRIPT = re.compile(r"(?is)<(script|style)\b.*?</\1>")

def limpiar_html(s, maximo=5000):
    """HTML (a veces escapado dos veces) a texto plano."""
    if not s:
        return ""
    s = str(s)
    for _ in range(2):
        if "&lt;" in s or "&amp;lt;" in s:
            s = html.unescape(s)
    s = _SCRIPT.sub(" ", s)
    s = re.sub(r"(?i)<li\b[^>]*>", "\n- ", s)
    s = _BLOQUE.sub("\n", s)
    s = _TAG.sub(" ", s)
    s = html.unescape(s).replace("\xa0", " ")
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    s = re.sub(r" ?\n ?", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s).strip()
    return s[:maximo]
