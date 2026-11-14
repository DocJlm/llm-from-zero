"""Check the static site's HTML hyperlinks and named destinations under its Pages base."""
import argparse
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from lxml import html


def audit(dist, base):
    base = '/' + base.strip('/') + '/'
    files = [dist / 'index.html', *sorted((dist / 'zh-cn').rglob('*.html'))]
    targets = {}
    routes = {}
    links = Counter()
    origins = Counter()
    for source in files:
        route = base + source.relative_to(dist).as_posix()
        if route.endswith('/index.html'):
            route = route[:-len('index.html')]
        else:
            route = route.removesuffix('.html')
        page = html.fromstring(source.read_bytes(), parser=html.HTMLParser(encoding='utf-8', huge_tree=True))
        identifiers = set(page.xpath('//*[@id]/@id | //a[@name]/@name'))
        targets[source] = identifiers
        routes[source] = route
        body_links = set(page.xpath('//main//a[@href]'))
        for anchor in page.xpath('//a[@href]'):
            href = anchor.get('href').strip()
            if anchor in body_links:
                where = 'heading_permalink' if 'header-anchor' in anchor.classes else 'main'
            else:
                where = 'outside_main'
            links[source, href] += 1
            origins[where] += 1

    @lru_cache(maxsize=None)
    def locate(url_path):
        path = unquote(url_path)
        if not path.startswith(base):
            return None
        relative = path[len(base):]
        if any(part in ('..', '.') or '\\' in part for part in relative.split('/')):
            return None
        if path.endswith('/'):
            candidates = [dist / relative / 'index.html']
        else:
            candidates = [dist / (relative + suffix) for suffix in ('', '.html', '/index.html')]
        return next((f for f in candidates if f.is_file()), None)

    counts = Counter()
    problems = []
    for (source, href), occurrences in links.items():
        raw = urlsplit(href)
        if raw.scheme or raw.netloc:
            counts['external_or_other_scheme'] += occurrences
            continue
        # Keep URLs within the site's mounted base, including relative directory links.
        parsed = urlsplit(urljoin(routes[source], href))
        target = locate(parsed.path)
        frag = unquote(parsed.fragment)
        error = None
        if target is None:
            error = 'missing_path'
        elif frag:
            if target not in targets or ':~:text=' in frag:
                counts['resource_or_text_fragment_unchecked'] += occurrences
            elif frag not in targets[target] and frag.lower() != 'top':
                error = 'missing_fragment'
            else:
                counts['same_page_fragment' if source == target else 'cross_page_fragment'] += occurrences
        else:
            counts['document' if target in targets else 'resource'] += occurrences
        if error:
            counts[error] += occurrences
            problems.append(dict(source=routes[source], href=href, error=error, occurrences=occurrences))
    assert sum(counts.values()) == sum(origins.values())
    return dict(base=base, html_pages=len(files), anchors_by_location=dict(origins),
                destinations_by_occurrence=dict(counts), problems=problems)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dist', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--base', default='/llm-from-zero/')
    args = parser.parse_args()
    report = audit(args.dist, args.base)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print({**report, 'problems': len(report['problems'])})
    raise SystemExit(bool(report['problems']))
