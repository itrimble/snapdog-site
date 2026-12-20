from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.references = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "id" and value:
                self.ids.add(value)
            if name in {"href", "src", "poster"} and value:
                self.references.append((self.getpos()[0], value))


def main():
    root = Path(__file__).resolve().parents[2]
    pages = {path: Page(path) for path in sorted(root.glob("*.html"))}
    broken = []
    count = 0
    for source, page in pages.items():
        for line, value in page.references:
            url = urlsplit(value)
            if url.scheme or url.netloc:
                continue
            path = unquote(url.path)
            if not path:
                target = source
            else:
                target = root / path.lstrip("/")
                if path.endswith("/"):
                    target /= "index.html"
            target = target.resolve()
            count += 1
            if not target.is_relative_to(root) or not target.is_file():
                broken.append(f"{source.name}:{line} missing {value}")
            elif url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
                broken.append(f"{source.name}:{line} missing fragment {value}")

    if broken:
        raise SystemExit("\n".join(broken))
    print(f"Checked {count} local links and assets across {len(pages)} pages.")


if __name__ == "__main__":
    main()
