"""Retain source locations without recording temporary query parameters in public evidence."""
from hashlib import sha256
from urllib.parse import unquote_plus, urlsplit, urlunsplit


def filtered_reference(url):
    # Preserve the exact spelling, order and quoting of retained parameters.
    if '?' not in url:
        return url
    parts = urlsplit(url)
    pairs = [(unquote_plus(item.partition('=')[0]).casefold(), item)
             for item in parts.query.split('&')]
    if any(key.startswith(('x-amz-', 'x-goog-')) or key == 'poc_token' for key, _ in pairs):
        # Signed URLs and temporary challenge redirects are not reproducible entry points.
        return urlunsplit((parts.scheme, parts.netloc, parts.path, '', ''))
    retained = [item for key, item in pairs if key != 'sealed_token']
    if len(retained) == len(pairs):
        return url
    return urlunsplit((parts.scheme, parts.netloc, parts.path, '&'.join(retained), parts.fragment))


def url_fields(**urls):
    result = {}
    for field, original in urls.items():
        clean = filtered_reference(original)
        result[field] = clean
        if clean != original:
            result[field+'_query_filtered'] = True
            result[field+'_query_sha256'] = sha256(urlsplit(original).query.encode()).hexdigest()
    return result
