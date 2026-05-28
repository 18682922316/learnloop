import bleach
import markdown

ALLOWED_TAGS = bleach.sanitizer.ALLOWED_TAGS | {
    "p",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "pre",
    "code",
    "table",
    "thead",
    "tbody",
    "tr",
    "th",
    "td",
    "blockquote",
    "hr",
    "img",
}


def render_markdown_safe(content_md: str) -> str:
    html = markdown.markdown(
        content_md,
        extensions=["tables", "fenced_code", "nl2br"],
    )
    return bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes={"a": ["href", "title"], "img": ["src", "alt", "title"]},
        protocols=["http", "https", "mailto"],
        strip=True,
    )
