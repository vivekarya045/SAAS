import csv
import json
import re
from pathlib import Path

INPUT_PATH = Path('result.json') if Path('result.json').exists() else Path('report.json')
OUTPUT_PATH = Path('output.csv')

MISSING = ''
ANSI_ESCAPE_RE = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')


def load_report(path):
    raw_bytes = path.read_bytes()
    for encoding in ('utf-8-sig', 'utf-16', 'utf-8'):
        try:
            return json.loads(raw_bytes.decode(encoding))
        except UnicodeDecodeError:
            continue
    return json.loads(raw_bytes.decode('utf-8', errors='ignore'))


def clean_text(value):
    if value is None:
        return MISSING
    if isinstance(value, dict):
        if '$date' in value:
            value = value.get('$date')
        else:
            return MISSING
    text = str(value)
    text = ANSI_ESCAPE_RE.sub('', text)
    text = text.replace('ΓÇö', '-')
    text = text.replace('Î“Ã‡Ã¶', '-')
    text = text.replace('\r', ' ').replace('\n', ' ').replace('\t', ' ')
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'^(?:m\s+)+', '', text)
    return text


def stringify_list(values, item_key=None):
    cleaned = []
    seen = set()
    for item in values or []:
        if isinstance(item, dict):
            if item_key == 'open_ports':
                port = item.get('port')
                if port not in (None, ''):
                    text = clean_text(port)
                    if text and text not in seen:
                        cleaned.append(text)
                        seen.add(text)
            elif item_key == 'vulnerabilities':
                parts = []
                name = clean_text(item.get('name'))
                severity = clean_text(item.get('severity'))
                description = clean_text(item.get('description'))
                if name:
                    parts.append(name)
                if severity:
                    parts.append(f'[{severity}]')
                if description:
                    parts.append(description)
                text = ' '.join(parts).strip()
                if text and text not in seen:
                    cleaned.append(text)
                    seen.add(text)
            elif item_key == 'ffuf_results':
                path_value = clean_text(item.get('path'))
                status = clean_text(item.get('status'))
                if path_value or status:
                    text = f'{path_value} ({status})'.strip()
                    if text and text not in seen:
                        cleaned.append(text)
                        seen.add(text)
            else:
                text = clean_text(item)
                if text and text not in seen:
                    cleaned.append(text)
                    seen.add(text)
        else:
            text = clean_text(item)
            if text and text not in seen:
                cleaned.append(text)
                seen.add(text)
    return ', '.join(cleaned)


def get_nested(data, *keys):
    current = data
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def bool_text(value):
    if value is None:
        return MISSING
    return 'true' if bool(value) else 'false'


def as_dict(value):
    return value if isinstance(value, dict) else {}


def first_non_empty(*values):
    for value in values:
        if value is None:
            continue
        if isinstance(value, str) and not value.strip():
            continue
        if isinstance(value, (list, dict, tuple, set)) and len(value) == 0:
            continue
        return value
    return None


def normalize_open_ports(subdomain):
    candidates = first_non_empty(
        subdomain.get('open_ports'),
        get_nested(subdomain, 'nmap', 'open_ports'),
        subdomain.get('ports')
    )
    normalized = []
    for item in candidates or []:
        if isinstance(item, dict):
            port = first_non_empty(item.get('port'), item.get('number'))
            if port is not None:
                normalized.append({'port': port})
        else:
            normalized.append({'port': item})
    return normalized


def normalize_waf(waf_value):
    if isinstance(waf_value, dict):
        return {
            'detected': waf_value.get('detected'),
            'name': waf_value.get('name')
        }
    if isinstance(waf_value, str):
        text = waf_value.strip()
        if not text:
            return {'detected': None, 'name': MISSING}
        lowered = text.lower()
        detected = lowered not in {'none', 'false', '0', 'unknown', 'n/a'}
        return {'detected': detected, 'name': text}
    return {'detected': None, 'name': MISSING}


def summarize_nuclei(subdomain, nuclei_matches):
    tool_outputs = subdomain.get('tool_outputs') or {}
    nuclei_output = tool_outputs.get('nuclei') or {}
    raw_output = clean_text(nuclei_output.get('raw_output'))

    # Older scans may contain a legacy nuclei CLI flag error string.
    # Keep CSV clean by treating it as missing/stale runtime output.
    if raw_output and 'flag provided but not defined:' in raw_output.lower():
        raw_output = MISSING

    if nuclei_matches:
        return f'matches:{len(nuclei_matches)}'
    if raw_output:
        return raw_output
    if 'nuclei' in tool_outputs:
        return 'executed'
    return MISSING


def extract_row(subdomain):
    vulnerabilities = subdomain.get('vulnerabilities') or []
    http = as_dict(subdomain.get('http'))
    https = as_dict(subdomain.get('https'))
    dnsx = as_dict(subdomain.get('dnsx'))
    tls = as_dict(first_non_empty(subdomain.get('tls_certificate'), subdomain.get('ssl_certificate')))
    risk = as_dict(subdomain.get('risk_analysis'))
    sqlmap = as_dict(subdomain.get('sqlmap'))
    wpscan = as_dict(subdomain.get('wpscan'))
    gau = as_dict(subdomain.get('gau'))
    waybackurls = as_dict(subdomain.get('waybackurls'))
    waf = normalize_waf(subdomain.get('waf'))

    location = as_dict(subdomain.get('location'))
    coords = as_dict(location.get('coordinates'))

    dns_resolvers = first_non_empty(dnsx.get('resolvers'), subdomain.get('dnsx_resolver'))
    dns_a_records = first_non_empty(dnsx.get('a_records'), subdomain.get('dnsx_a'))

    technologies = first_non_empty(
        subdomain.get('technologies'),
        subdomain.get('httpx_tech'),
        []
    ) or []

    ffuf_results = first_non_empty(
        get_nested(subdomain, 'ffuf', 'results'),
        subdomain.get('ffuf_results'),
        []
    ) or []

    open_ports = normalize_open_ports(subdomain)

    nuclei_matches = subdomain.get('nuclei_matches') or [
        item for item in vulnerabilities
        if isinstance(item, dict) and str(item.get('tool', '')).lower() == 'nuclei'
    ]

    tls_hashes = as_dict(first_non_empty(tls.get('fingerprint_hashes'), subdomain.get('httpx_tls_fingerprint_hash')))

    total_vulnerabilities = first_non_empty(
        subdomain.get('total_real_vulnerabilities'),
        subdomain.get('total_findings'),
        len(vulnerabilities)
    )

    ip_address = first_non_empty(
        subdomain.get('ip_address'),
        location.get('ip'),
        (dns_a_records[0] if isinstance(dns_a_records, list) and dns_a_records else None),
        (subdomain.get('httpx_a')[0] if isinstance(subdomain.get('httpx_a'), list) and subdomain.get('httpx_a') else None)
    )

    return {
        'subdomain': clean_text(subdomain.get('subdomain')),
        'domain': clean_text(subdomain.get('domain')),
        'scan_id': clean_text(subdomain.get('scan_id')),
        'timestamp': clean_text(first_non_empty(subdomain.get('timestamp'), subdomain.get('scanned_at'))),
        'ip_address': clean_text(ip_address),
        'city': clean_text(location.get('city')),
        'country': clean_text(location.get('country')),
        'latitude': clean_text(first_non_empty(coords.get('lat'), location.get('latitude'))),
        'longitude': clean_text(first_non_empty(coords.get('lng'), location.get('longitude'))),
        'open_ports': stringify_list(open_ports, 'open_ports'),
        'http_status_code': clean_text(first_non_empty(http.get('status_code'), subdomain.get('httpx_status_code'), subdomain.get('status_code'))),
        'http_web_server': clean_text(first_non_empty(http.get('web_server'), subdomain.get('httpx_webserver'))),
        'http_content_length': clean_text(first_non_empty(http.get('content_length_bytes'), subdomain.get('httpx_content_length'))),
        'http_page_title': clean_text(first_non_empty(http.get('page_title'), subdomain.get('httpx_title'))),
        'https_status_code': clean_text(first_non_empty(https.get('status_code'), subdomain.get('https_status_code'))),
        'https_web_server': clean_text(first_non_empty(https.get('web_server'), subdomain.get('https_web_server'))),
        'https_tls_version': clean_text(first_non_empty(https.get('tls_version'), subdomain.get('https_tls_version'), subdomain.get('httpx_tls_version'))),
        'dns_status_code': clean_text(first_non_empty(dnsx.get('status_code'), subdomain.get('dnsx_status_code'))),
        'dns_ttl': clean_text(first_non_empty(dnsx.get('ttl'), subdomain.get('dnsx_ttl'))),
        'dns_resolvers': stringify_list(dns_resolvers),
        'dns_a_records': stringify_list(dns_a_records),
        'tls_subject_cn': clean_text(first_non_empty(tls.get('subject_cn'), subdomain.get('httpx_tls_subject_cn'))),
        'tls_subject_alt_names': stringify_list(first_non_empty(tls.get('subject_alt_names'), subdomain.get('httpx_tls_subject_an'))),
        'tls_issuer_cn': clean_text(first_non_empty(tls.get('issuer_cn'), subdomain.get('httpx_tls_issuer_cn'))),
        'tls_issuer_org': stringify_list(first_non_empty(tls.get('issuer_org'), subdomain.get('httpx_tls_issuer_org'))),
        'tls_valid_from': clean_text(first_non_empty(tls.get('valid_from'), tls.get('not_before'), subdomain.get('httpx_tls_not_before'))),
        'tls_valid_to': clean_text(first_non_empty(tls.get('valid_to'), tls.get('not_after'), subdomain.get('httpx_tls_not_after'))),
        'tls_version': clean_text(first_non_empty(tls.get('tls_version'), subdomain.get('httpx_tls_version'))),
        'tls_cipher': clean_text(first_non_empty(tls.get('cipher'), subdomain.get('httpx_tls_cipher'))),
        'tls_md5': clean_text(tls_hashes.get('md5')),
        'tls_sha1': clean_text(tls_hashes.get('sha1')),
        'tls_sha256': clean_text(tls_hashes.get('sha256')),
        'wildcard_certificate': bool_text(first_non_empty(tls.get('wildcard_certificate'), subdomain.get('httpx_tls_wildcard_certificate'))),
        'waf_detected': bool_text(waf.get('detected')),
        'waf_name': clean_text(waf.get('name')),
        'technologies': stringify_list(technologies),
        'total_vulnerabilities': clean_text(total_vulnerabilities),
        'vulnerability_names': stringify_list([item.get('name') for item in vulnerabilities if isinstance(item, dict)]),
        'vulnerability_severity': stringify_list([item.get('severity') for item in vulnerabilities if isinstance(item, dict)]),
        'vulnerability_descriptions': stringify_list([item.get('description') for item in vulnerabilities if isinstance(item, dict)]),
        'nuclei': summarize_nuclei(subdomain, nuclei_matches),
        'ffuf_paths': stringify_list([item.get('path') for item in ffuf_results if isinstance(item, dict)]),
        'ffuf_status_codes': stringify_list([item.get('status') for item in ffuf_results if isinstance(item, dict)]),
        'nuclei_match_count': str(len(nuclei_matches)),
        'nuclei_match_names': stringify_list([item.get('name') for item in nuclei_matches if isinstance(item, dict)]),
        'nuclei_match_severity': stringify_list([item.get('severity') for item in nuclei_matches if isinstance(item, dict)]),
        'nuclei_match_descriptions': stringify_list([item.get('description') for item in nuclei_matches if isinstance(item, dict)]),
        'nuclei_match_matched_at': stringify_list([item.get('matched_at') for item in nuclei_matches if isinstance(item, dict)]),
        'risk_level': clean_text(risk.get('risk_level')),
        'risk_score': clean_text(risk.get('risk_score')),
        'risk_summary': clean_text(risk.get('summary')),
        'identified_risks': stringify_list(risk.get('identified_risks')),
        'recommended_fixes': stringify_list(risk.get('recommended_fixes')),
        'sqlmap_injectable': bool_text(bool(sqlmap.get('injectable_params')) or bool(sqlmap.get('payloads'))),
        'wpscan_detected': bool_text(bool(wpscan) and not bool(wpscan.get('skipped'))),
        'wordpress': bool_text(wpscan.get('is_wordpress')),
        'gau_total_urls': clean_text(first_non_empty(gau.get('total_urls'), get_nested(subdomain, 'gau', 'total_urls'))),
        'wayback_total_urls': clean_text(first_non_empty(waybackurls.get('total_urls'), get_nested(subdomain, 'waybackurls', 'total_urls'))),
    }


def main():
    report = load_report(INPUT_PATH)
    rows = [extract_row(subdomain) for subdomain in report.get('subdomains', [])]

    headers = [
        'subdomain',
        'domain',
        'scan_id',
        'timestamp',
        'ip_address',
        'city',
        'country',
        'latitude',
        'longitude',
        'open_ports',
        'http_status_code',
        'http_web_server',
        'http_content_length',
        'http_page_title',
        'https_status_code',
        'https_web_server',
        'https_tls_version',
        'dns_status_code',
        'dns_ttl',
        'dns_resolvers',
        'dns_a_records',
        'tls_subject_cn',
        'tls_subject_alt_names',
        'tls_issuer_cn',
        'tls_issuer_org',
        'tls_valid_from',
        'tls_valid_to',
        'tls_version',
        'tls_cipher',
        'tls_md5',
        'tls_sha1',
        'tls_sha256',
        'wildcard_certificate',
        'waf_detected',
        'waf_name',
        'technologies',
        'total_vulnerabilities',
        'vulnerability_names',
        'vulnerability_severity',
        'vulnerability_descriptions',
        'nuclei',
        'ffuf_paths',
        'ffuf_status_codes',
        'nuclei_match_count',
        'nuclei_match_names',
        'nuclei_match_severity',
        'nuclei_match_descriptions',
        'nuclei_match_matched_at',
        'risk_level',
        'risk_score',
        'risk_summary',
        'identified_risks',
        'recommended_fixes',
        'sqlmap_injectable',
        'wpscan_detected',
        'wordpress',
        'gau_total_urls',
        'wayback_total_urls',
    ]

    with OUTPUT_PATH.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
