#!/usr/bin/env python3
"""Build the oxcrawl documentation site from Markdown in this repository."""

from __future__ import annotations

import argparse
import html
import posixpath
import re
import shutil
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
GITHUB_BLOB = "https://github.com/oxcrawl/core/blob/main/"
PAGES = [
    ("pages/index.md", "/", "Install", "Use"),
    ("pages/lan.md", "/lan/", "LAN", "Use"),
    ("pages/architecture.md", "/architecture/", "Architecture", "Use"),
    ("pages/mcp-clients.md", "/mcp-clients/", "MCP clients", "Use"),
    ("pages/cncf/sandbox-proposal.md", "/cncf/", "CNCF draft", "Project"),
    ("pages/crawling-semantics.md", "/crawling-semantics/", "Crawling semantics", "Reference"),
    ("pages/content-quality.md", "/content-quality/", "Content quality", "Reference"),
    ("pages/rendered-text.md", "/rendered-text/", "Rendered text", "Reference"),
    ("pages/request-signing.md", "/request-signing/", "Request signing", "Reference"),
    ("pages/io-migration.md", "/io-migration/", "I/O migration", "Reference"),
    ("pages/local-admit-rpc.md", "/local-admit-rpc/", "Local admit RPC", "Reference"),
    ("pages/native-source.md", "/native-source/", "Native source", "Reference"),
]
EXTERNAL = [
    ("https://github.com/oxcrawl/core/blob/main/CONTRIBUTING.md", "Contributing", "Project"),
    ("https://github.com/oxcrawl/core/blob/main/GOVERNANCE.md", "Governance", "Project"),
    ("https://github.com/oxcrawl/core/blob/main/SECURITY.md", "Security", "Project"),
    ("https://github.com/oxcrawl/core/blob/main/ROADMAP.md", "Roadmap", "Project"),
    ("https://github.com/oxcrawl/core/blob/main/ADOPTERS.md", "Adopters", "Project"),
    ("https://github.com/oxcrawl/core/blob/main/MAINTAINERS.md", "Maintainers", "Project"),
    ("https://github.com/oxcrawl/core/blob/main/CODE_OF_CONDUCT.md", "Code of conduct", "Project"),
]
PAGE_BY_SOURCE = {source: (url, title, group) for source, url, title, group in PAGES}
LINK = re.compile(r'href="([^"]+)"')


def rewrite_links(rendered: str, source: str) -> str:
    base = posixpath.dirname(source)

    def replace(match: re.Match[str]) -> str:
        href = match.group(1)
        if href.startswith(("#", "mailto:", "http://", "https://")):
            return match.group(0)
        path, separator, anchor = href.partition("#")
        if path == "":
            return match.group(0)
        resolved = posixpath.normpath(posixpath.join(base, path))
        page = PAGE_BY_SOURCE.get(resolved)
        if page is not None:
            url = page[0]
        elif resolved == "README.md":
            url = "/"
        else:
            url = GITHUB_BLOB + resolved
        if separator:
            url += "#" + anchor
        return f'href="{html.escape(url, quote=True)}"'

    return LINK.sub(replace, rendered)


def convert_mermaid(rendered: str) -> str:
    return re.sub(
        r'<pre><code class="language-mermaid">(.*?)</code></pre>',
        lambda match: "<div class=\"mermaid\">"
        + html.unescape(match.group(1))
        + "</div>",
        rendered,
        flags=re.DOTALL,
    )


def navigation(current: str) -> str:
    groups: dict[str, list[str]] = {}
    for source, url, title, group in PAGES:
        current_attr = " aria-current=\"page\"" if source == current else ""
        groups.setdefault(group, []).append(
            f'<li><a href="{html.escape(url)}"{current_attr}>{html.escape(title)}</a></li>'
        )
    for url, title, group in EXTERNAL:
        groups.setdefault(group, []).append(
            f'<li><a href="{html.escape(url)}">{html.escape(title)}</a></li>'
        )
    parts = []
    for group, links in groups.items():
        parts.append(
            f"<h2>{html.escape(group)}</h2><ul>{''.join(links)}</ul>"
        )
    return "".join(parts)


def render(source: str, url: str, title: str, body: str) -> str:
    page_title = "oxcrawl" if url == "/" else f"{title} · oxcrawl"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(page_title)}</title>
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/favicon.svg">
  <link rel="stylesheet" href="/assets/site.css">
</head>
<body>
  <a class="skip" href="#content">Skip to content</a>
  <div class="layout">
    <nav class="nav" aria-label="Documentation">
      <a class="brand" href="/">oxcrawl</a>
      <p class="site">Open-source crawler for one machine or a Linux host on the LAN.</p>
      {navigation(source)}
    </nav>
    <main class="content" id="content">
      <article>
        {body}
      </article>
      <footer class="site">
        <p>Apache-2.0. Documentation is <a href="https://github.com/oxcrawl/oxcrawl.github.io">oxcrawl/oxcrawl.github.io</a>. The crawler is <a href="https://github.com/oxcrawl/core">oxcrawl/core</a>. <a href="https://oxcrawl.com/">oxcrawl.com</a> is a separate hosted service.</p>
      </footer>
    </main>
  </div>
  <script type="module">
    import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.esm.min.mjs";
    mermaid.initialize({{ startOnLoad: true, securityLevel: "strict" }});
  </script>
</body>
</html>
"""


def build(output: Path) -> None:
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    converter = markdown.Markdown(
        extensions=["tables", "fenced_code", "sane_lists", "toc"]
    )
    for source, url, title, _group in PAGES:
        text = (ROOT / source).read_text()
        converter.reset()
        body = convert_mermaid(rewrite_links(converter.convert(text), source))
        destination = output / "index.html" if url == "/" else output / url.strip("/") / "index.html"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(render(source, url, title, body))
    assets = output / "assets"
    assets.mkdir()
    shutil.copyfile(ROOT / "assets" / "site.css", assets / "site.css")
    shutil.copyfile(ROOT / "favicon.svg", output / "favicon.svg")
    (output / "404.html").write_text(render("", "/404.html", "Page not found", "<h1>Page not found</h1><p>That page is not in this documentation set. Start at the <a href=\"/\">install page</a>.</p>"))
    (output / ".nojekyll").write_text("")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("site"))
    args = parser.parse_args()
    build(args.output.resolve())


if __name__ == "__main__":
    main()
