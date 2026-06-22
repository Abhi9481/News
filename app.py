from flask import Flask, jsonify, request, send_from_directory
import feedparser
import requests
from bs4 import BeautifulSoup
import re
import base64
import json
import random
from datetime import datetime
from urllib.parse import quote, urlparse, urljoin
import concurrent.futures

app = Flask(__name__, static_folder='static')

# ── Rotating user agents ──
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
]

def get_headers(referer=None):
    h = {
        'User-Agent': random.choice(USER_AGENTS),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }
    if referer:
        h['Referer'] = referer
    return h

# ── Google News topic IDs ──
CATEGORY_TOPICS = {
    'general':       'CAAqJggKIiBDQkFTRWdvSUwyMHZNRFZxYUdjU0FtVnVHZ0pKVGlnQVAB',
    'sports':        'CAAqJggKIiBDQkFTRWdvSUwyMHZNRFp1ZEdvU0FtVnVHZ0pKVGlnQVAB',
    'technology':    'CAAqJggKIiBDQkFTRWdvSUwyMHZNRGRqTVhZU0FtVnVHZ0pKVGlnQVAB',
    'business':      'CAAqJggKIiBDQkFTRWdvSUwyMHZNRGx6TVdZU0FtVnVHZ0pKVGlnQVAB',
    'entertainment': 'CAAqJggKIiBDQkFTRWdvSUwyMHZNREpxYUhjU0FtVnVHZ0pKVGlnQVAB',
    'health':        'CAAqIQgKIhtDQkFTRGdvSUwyMHZNR3QwTlRFU0FtVnVLQUFQAQ',
    'science':       'CAAqJggKIiBDQkFTRWdvSUwyMHZNRFp0Y1RjU0FtVnVHZ0pKVGlnQVAB',
    'world':         'CAAqJggKIiBDQkFTRWdvSUwyMHZNRGx1YlY4U0FtVnVHZ0pKVGlnQVAB',
    'politics':      'CAAqIQgKIhtDQkFTRGdvSUwyMHZNR1Z5WlhJU0FtVnVLQUFQAQ',
}

COUNTRIES = {
    'IN': {'name': 'India',          'hl': 'en-IN', 'gl': 'IN', 'ceid': 'IN:en',       'flag': '🇮🇳'},
    'US': {'name': 'United States',  'hl': 'en-US', 'gl': 'US', 'ceid': 'US:en',       'flag': '🇺🇸'},
    'GB': {'name': 'United Kingdom', 'hl': 'en-GB', 'gl': 'GB', 'ceid': 'GB:en',       'flag': '🇬🇧'},
    'AU': {'name': 'Australia',      'hl': 'en-AU', 'gl': 'AU', 'ceid': 'AU:en',       'flag': '🇦🇺'},
    'CA': {'name': 'Canada',         'hl': 'en-CA', 'gl': 'CA', 'ceid': 'CA:en',       'flag': '🇨🇦'},
    'SG': {'name': 'Singapore',      'hl': 'en-SG', 'gl': 'SG', 'ceid': 'SG:en',       'flag': '🇸🇬'},
    'ZA': {'name': 'South Africa',   'hl': 'en-ZA', 'gl': 'ZA', 'ceid': 'ZA:en',       'flag': '🇿🇦'},
    'DE': {'name': 'Germany',        'hl': 'de',    'gl': 'DE', 'ceid': 'DE:de',       'flag': '🇩🇪'},
    'FR': {'name': 'France',         'hl': 'fr',    'gl': 'FR', 'ceid': 'FR:fr',       'flag': '🇫🇷'},
    'JP': {'name': 'Japan',          'hl': 'ja',    'gl': 'JP', 'ceid': 'JP:ja',       'flag': '🇯🇵'},
    'CN': {'name': 'China',          'hl': 'zh-CN', 'gl': 'CN', 'ceid': 'CN:zh-Hans',  'flag': '🇨🇳'},
    'BR': {'name': 'Brazil',         'hl': 'pt-BR', 'gl': 'BR', 'ceid': 'BR:pt-419',   'flag': '🇧🇷'},
    'AE': {'name': 'UAE',            'hl': 'en-AE', 'gl': 'AE', 'ceid': 'AE:en',       'flag': '🇦🇪'},
    'PK': {'name': 'Pakistan',       'hl': 'en-PK', 'gl': 'PK', 'ceid': 'PK:en',       'flag': '🇵🇰'},
}

INDIA_STATES = {
    'all': 'India',
    'andhra-pradesh': 'Andhra Pradesh', 'arunachal-pradesh': 'Arunachal Pradesh',
    'assam': 'Assam', 'bihar': 'Bihar', 'chhattisgarh': 'Chhattisgarh',
    'delhi': 'Delhi', 'goa': 'Goa', 'gujarat': 'Gujarat', 'haryana': 'Haryana',
    'himachal-pradesh': 'Himachal Pradesh', 'jharkhand': 'Jharkhand',
    'karnataka': 'Karnataka', 'kerala': 'Kerala', 'madhya-pradesh': 'Madhya Pradesh',
    'maharashtra': 'Maharashtra', 'manipur': 'Manipur', 'meghalaya': 'Meghalaya',
    'mizoram': 'Mizoram', 'nagaland': 'Nagaland', 'odisha': 'Odisha',
    'punjab': 'Punjab India', 'rajasthan': 'Rajasthan', 'sikkim': 'Sikkim',
    'tamil-nadu': 'Tamil Nadu', 'telangana': 'Telangana', 'tripura': 'Tripura',
    'uttar-pradesh': 'Uttar Pradesh', 'uttarakhand': 'Uttarakhand',
    'west-bengal': 'West Bengal', 'jammu-kashmir': 'Jammu Kashmir', 'ladakh': 'Ladakh',
}

US_STATES = {
    'all': 'United States', 'california': 'California', 'texas': 'Texas',
    'new-york': 'New York', 'florida': 'Florida', 'illinois': 'Illinois',
    'pennsylvania': 'Pennsylvania', 'ohio': 'Ohio', 'georgia': 'Georgia state',
    'washington': 'Washington state', 'arizona': 'Arizona',
    'massachusetts': 'Massachusetts', 'michigan': 'Michigan',
}

STATES_BY_COUNTRY = {'IN': INDIA_STATES, 'US': US_STATES}

# Domains that block scraping or return paywalls
SKIP_DOMAINS = {
    'nytimes.com', 'wsj.com', 'ft.com', 'bloomberg.com',
    'washingtonpost.com', 'economist.com', 'thetimes.co.uk',
}


# ─────────────────────────────────────────────────────────
#  STEP 1: Decode Google News encoded URL → real article URL
# ─────────────────────────────────────────────────────────
def decode_gnews_url(gnews_url):
    """
    Google News RSS article URLs are base64-encoded.
    Decode to extract the real source article URL.
    """
    try:
        if '/rss/articles/' not in gnews_url:
            return None
        encoded = gnews_url.split('/rss/articles/')[-1].split('?')[0]
        # Fix base64 padding
        padding = (4 - len(encoded) % 4) % 4
        encoded += '=' * padding
        decoded_bytes = base64.b64decode(encoded)
        decoded_str = decoded_bytes.decode('latin-1')
        # Find https:// URL in decoded string, must NOT be google.com
        matches = re.findall(r'https?://[^\x00-\x1f\x7f\s"<>\\]+', decoded_str)
        for m in matches:
            m = m.rstrip('.,;)')
            if 'google.com' not in m and 'gstatic.com' not in m and len(m) > 15:
                return m
    except Exception as e:
        print(f'[DECODE] Error: {e}')
    return None


def resolve_redirect(url, timeout=8):
    """Follow HTTP redirects to get the final real URL."""
    try:
        s = requests.Session()
        s.headers.update(get_headers())
        s.max_redirects = 10
        r = s.get(url, timeout=timeout, allow_redirects=True, stream=True)
        r.close()
        final = r.url
        # If still on google, return original
        if 'google.com' in final:
            return url
        return final
    except Exception:
        return url


def get_real_url(gnews_link):
    """
    Get the actual article URL from a Google News RSS link.
    Priority: base64 decode → HTTP redirect follow
    """
    # Try base64 decode first (fastest, no network)
    decoded = decode_gnews_url(gnews_link)
    if decoded and 'google.com' not in decoded:
        return decoded

    # Fallback: follow redirects
    resolved = resolve_redirect(gnews_link)
    if 'google.com' not in resolved:
        return resolved

    # Last resort: return original link
    return gnews_link


# ─────────────────────────────────────────────────────────
#  STEP 2: Scrape image from the REAL article page
#  NEVER scrape from news.google.com
# ─────────────────────────────────────────────────────────
def scrape_image_from_article(article_url):
    """
    Fetch the actual news article page and extract its hero image.
    Returns image URL string, or '' if nothing found.
    """
    if not article_url:
        return ''

    # Hard block: never scrape from google.com — that gives the GE logo
    parsed = urlparse(article_url)
    domain = parsed.netloc.replace('www.', '').lower()
    if 'google.com' in domain or 'google.co' in domain:
        print(f'[IMG] ⛔ Skipping google domain: {domain}')
        return ''

    # Skip known paywall/blocker domains
    if any(s in domain for s in SKIP_DOMAINS):
        print(f'[IMG] ⚠ Skipping known blocker: {domain}')
        return ''

    try:
        session = requests.Session()
        session.headers.update(get_headers(referer='https://www.google.com/'))
        r = session.get(article_url, timeout=10, allow_redirects=True)

        # If we got redirected back to google, abort
        if 'google.com' in r.url:
            print(f'[IMG] ⛔ Redirected to google: {r.url}')
            return ''

        if r.status_code not in (200, 201):
            print(f'[IMG] ✗ HTTP {r.status_code}: {article_url[:60]}')
            return ''

        soup = BeautifulSoup(r.content, 'lxml')
        base = r.url

        # ── Priority 1: og:image (most reliable, used by all major news sites) ──
        for attr_name in ['og:image', 'og:image:secure_url', 'og:image:url']:
            tag = soup.find('meta', property=attr_name)
            if tag:
                src = tag.get('content', '').strip()
                img = validate_and_fix_url(src, base)
                if img:
                    print(f'[IMG] ✓ og:image from {domain}: {img[:60]}')
                    return img

        # ── Priority 2: twitter:image ──
        for attr_name in ['twitter:image', 'twitter:image:src']:
            tag = (soup.find('meta', attrs={'name': attr_name}) or
                   soup.find('meta', property=attr_name))
            if tag:
                src = tag.get('content', '').strip()
                img = validate_and_fix_url(src, base)
                if img:
                    print(f'[IMG] ✓ twitter:image from {domain}: {img[:60]}')
                    return img

        # ── Priority 3: JSON-LD structured data ──
        for script in soup.find_all('script', type='application/ld+json'):
            try:
                data = json.loads(script.string or '{}')
                if isinstance(data, list):
                    data = data[0] if data else {}
                # Handle nested @graph
                if '@graph' in data:
                    for item in data['@graph']:
                        img_val = item.get('image', '')
                        img_url = extract_image_from_jsonld(img_val, base)
                        if img_url:
                            print(f'[IMG] ✓ JSON-LD from {domain}: {img_url[:60]}')
                            return img_url
                img_val = data.get('image', '') or data.get('thumbnailUrl', '')
                img_url = extract_image_from_jsonld(img_val, base)
                if img_url:
                    print(f'[IMG] ✓ JSON-LD from {domain}: {img_url[:60]}')
                    return img_url
            except Exception:
                pass

        # ── Priority 4: <link rel="image_src"> ──
        link_tag = soup.find('link', rel='image_src')
        if link_tag:
            src = link_tag.get('href', '').strip()
            img = validate_and_fix_url(src, base)
            if img:
                return img

        # ── Priority 5: First large <img> inside article/main ──
        container = (soup.find('article') or
                     soup.find('div', class_=re.compile(r'article[-_]?(body|content|text)', re.I)) or
                     soup.find('main'))
        if container:
            for img_tag in container.find_all('img', src=True):
                img = extract_from_img_tag(img_tag, base)
                if img:
                    print(f'[IMG] ✓ article img from {domain}: {img[:60]}')
                    return img

        # ── Priority 6: Any large img in page ──
        for img_tag in soup.find_all('img', src=True)[:20]:
            img = extract_from_img_tag(img_tag, base)
            if img:
                print(f'[IMG] ✓ page img from {domain}: {img[:60]}')
                return img

        print(f'[IMG] ✗ No image found: {domain}')
        return ''

    except Exception as e:
        print(f'[IMG] ✗ Exception for {article_url[:60]}: {e}')
        return ''


def extract_image_from_jsonld(img_val, base):
    if not img_val:
        return ''
    if isinstance(img_val, str):
        return validate_and_fix_url(img_val, base)
    if isinstance(img_val, dict):
        url = img_val.get('url', '') or img_val.get('contentUrl', '')
        return validate_and_fix_url(url, base)
    if isinstance(img_val, list) and img_val:
        first = img_val[0]
        if isinstance(first, str):
            return validate_and_fix_url(first, base)
        if isinstance(first, dict):
            url = first.get('url', '') or first.get('contentUrl', '')
            return validate_and_fix_url(url, base)
    return ''


def extract_from_img_tag(img_tag, base):
    """Extract and validate image URL from an <img> tag."""
    # Try src, data-src, data-lazy-src etc.
    src = (img_tag.get('src', '') or
           img_tag.get('data-src', '') or
           img_tag.get('data-lazy-src', '') or
           img_tag.get('data-original', '')).strip()

    if not src or src.startswith('data:'):
        return ''

    # Skip tiny images
    for dim_attr in ['width', 'height', 'data-width', 'data-height']:
        val = img_tag.get(dim_attr, '')
        try:
            if int(str(val).replace('px', '')) < 80:
                return ''
        except Exception:
            pass

    # Skip logos, icons, ads
    skip_keywords = ['logo', 'icon', 'sprite', 'pixel', 'tracking',
                     '1x1', 'blank', 'avatar', 'profile', 'author',
                     'advertisement', 'banner', 'ad-', '-ad.', 'placeholder']
    src_lower = src.lower()
    if any(kw in src_lower for kw in skip_keywords):
        return ''

    return validate_and_fix_url(src, base)


def validate_and_fix_url(src, base_url=''):
    """Make URL absolute and validate it's a real image, NOT from google.com."""
    if not src or not isinstance(src, str):
        return ''
    src = src.strip()
    if src.startswith('data:'):
        return ''

    # Make absolute
    if src.startswith('//'):
        src = 'https:' + src
    elif src.startswith('/') and base_url:
        p = urlparse(base_url)
        src = f'{p.scheme}://{p.netloc}{src}'
    elif not src.startswith('http'):
        if base_url:
            src = urljoin(base_url, src)
        else:
            return ''

    # ── CRITICAL: reject anything from google.com / gstatic.com ──
    src_domain = urlparse(src).netloc.lower()
    if any(g in src_domain for g in ['google.com', 'gstatic.com', 'googleapis.com', 'googleusercontent.com']):
        return ''

    # Must look like an image
    src_lower = src.lower()
    has_image_ext = any(e in src_lower for e in ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.avif'])
    has_image_path = any(p in src_lower for p in ['/image', '/photo', '/img/', '/media/', '/upload',
                                                    'cdn.', 'static.', 'assets.', 'pictures.',
                                                    'thumbnail', 'cover', 'hero', 'featured'])
    if not (has_image_ext or has_image_path) and len(src) < 30:
        return ''

    return src


# ── Build Google News RSS URL ──
def build_rss_url(category, country_code, state=None, date=None):
    c = COUNTRIES.get(country_code, COUNTRIES['IN'])
    hl, gl, ceid = c['hl'], c['gl'], c['ceid']

    if state and state != 'all':
        states_map = STATES_BY_COUNTRY.get(country_code, {})
        state_name = states_map.get(state, state.replace('-', ' ').title())
        cat_label = category if category != 'general' else ''
        query = f'{state_name} {cat_label}'.strip()
        if date:
            query += f' after:{date} before:{date}'
        return f'https://news.google.com/rss/search?q={quote(query)}&hl={hl}&gl={gl}&ceid={ceid}'

    if category in ('general', 'world') and not date:
        return f'https://news.google.com/rss?hl={hl}&gl={gl}&ceid={ceid}'

    if date:
        query = f'{c["name"]} {category if category != "general" else ""}'.strip()
        query += f' after:{date} before:{date}'
        return f'https://news.google.com/rss/search?q={quote(query)}&hl={hl}&gl={gl}&ceid={ceid}'

    topic_id = CATEGORY_TOPICS.get(category)
    if topic_id:
        return f'https://news.google.com/rss/topics/{topic_id}?hl={hl}&gl={gl}&ceid={ceid}'

    return f'https://news.google.com/rss/search?q={quote(c["name"] + " " + category)}&hl={hl}&gl={gl}&ceid={ceid}'


# ── Fetch RSS + parallel image enrichment ──
def fetch_rss(rss_url):
    try:
        session = requests.Session()
        session.headers.update(get_headers())
        r = session.get(rss_url, timeout=14)
        if r.status_code != 200:
            print(f'RSS HTTP {r.status_code}: {rss_url}')
            return []

        feed = feedparser.parse(r.content)
        raw_articles = []

        for entry in feed.entries[:10]:
            # Clean title — strip HTML and "- Source Name" suffix
            raw_title = entry.title or ''
            title_text = BeautifulSoup(raw_title, 'lxml').get_text().strip()
            source = ''
            if hasattr(entry, 'source'):
                source = entry.source.get('title', '')
            if ' - ' in title_text:
                parts = title_text.rsplit(' - ', 1)
                title_text = parts[0].strip()
                if not source:
                    source = parts[1].strip()

            # Clean description — strip ALL HTML tags
            raw_desc = entry.get('summary', '') or ''
            clean_desc = BeautifulSoup(raw_desc, 'lxml').get_text(separator=' ', strip=True)
            if clean_desc.startswith(title_text[:40]):
                clean_desc = ''

            # Resolve the real article URL (not google.com)
            gnews_link = entry.link or ''
            real_url = get_real_url(gnews_link)
            print(f'[URL] {source}: {real_url[:80]}')

            raw_articles.append({
                'title':       title_text,
                'url':         real_url,
                'gnews_url':   gnews_link,
                'source':      source,
                'publishedAt': entry.get('published', ''),
                'description': clean_desc,
                'image':       '',
            })

        # Fetch images in parallel — each from its REAL article URL
        def enrich(art):
            art['image'] = scrape_image_from_article(art['url'])
            return art

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            enriched = list(ex.map(enrich, raw_articles))

        return enriched

    except Exception as e:
        print(f'[RSS] Error: {e}')
        return []


# ── Routes ──
@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/api/countries')
def get_countries():
    return jsonify([{'code': k, 'name': v['name'], 'flag': v['flag']} for k, v in COUNTRIES.items()])

@app.route('/api/states/<country_code>')
def get_states(country_code):
    states = STATES_BY_COUNTRY.get(country_code.upper(), {})
    return jsonify([{'code': k, 'name': v} for k, v in states.items()])

@app.route('/api/news')
def get_news():
    category = request.args.get('category', 'general')
    country  = request.args.get('country', 'IN').upper()
    state    = request.args.get('state', 'all')
    date     = request.args.get('date', '')

    if date:
        try:
            if datetime.strptime(date, '%Y-%m-%d').date() > datetime.now().date():
                return jsonify({'error': 'Cannot fetch future news', 'articles': []}), 400
        except Exception:
            date = ''

    rss_url = build_rss_url(category, country, state if state != 'all' else None, date or None)
    articles = fetch_rss(rss_url)
    return jsonify({
        'articles': articles, 'total': len(articles),
        'category': category, 'country': country,
        'state': state, 'date': date or datetime.now().strftime('%Y-%m-%d'),
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000, threaded=True, use_reloader=False)
