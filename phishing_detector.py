import re
import ipaddress
from urllib.parse import urlparse, unquote


# Common URL shorteners
SHORTENERS = [
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "is.gd",
    "cutt.ly",
    "shorturl.at",
    "rb.gy",
    "rebrand.ly",
    "ow.ly",
    "buff.ly"
]


# Words commonly used in phishing links
SUSPICIOUS_KEYWORDS = [
    "login",
    "signin",
    "verify",
    "verification",
    "secure",
    "account",
    "password",
    "update",
    "confirm",
    "banking",
    "wallet",
    "credential",
    "suspended"
]


def detect_phishing_urls(text):

    # Extract URLs from email text
    urls = re.findall(
        r'https?://[^\s<>"\']+',
        text or "",
        re.IGNORECASE
    )

    suspicious_urls = []
    reasons = []

    for original_url in urls:

        # Remove common punctuation at the end of URLs
        url = original_url.rstrip(".,;:!?)]}")

        parsed = urlparse(url)

        domain = parsed.hostname

        if not domain:
            continue

        domain = domain.lower().rstrip(".")

        url_reasons = []

        # 1. Check URL shorteners
        if domain in SHORTENERS:
            url_reasons.append("URL shortener detected")

        # 2. Check IP address instead of domain
        try:
            ipaddress.ip_address(domain)
            url_reasons.append("URL uses an IP address")
        except ValueError:
            pass

        # 3. Check misleading username/password format
        if parsed.username or parsed.password:
            url_reasons.append(
                "URL contains misleading login information"
            )

        # 4. Check encoded domain (Punycode)
        if any(
            label.startswith("xn--")
            for label in domain.split(".")
        ):
            url_reasons.append("Encoded domain detected")

        

        # 6. Check excessive subdomains
        if len(domain.split(".")) > 4:
            url_reasons.append("Excessive subdomains detected")

        # 7. Check suspicious keywords in URL
        decoded_url = unquote(url).lower()

        for keyword in SUSPICIOUS_KEYWORDS:

            if keyword in decoded_url:
                url_reasons.append(
                    f"Suspicious keyword detected: {keyword}"
                )

        # 8. Check unusual URL ports
        try:
            port = parsed.port

            if port is not None and port not in [80, 443]:
                url_reasons.append("Unusual URL port detected")

        except ValueError:
            url_reasons.append("Invalid URL port detected")

        # Save suspicious URL and its reasons
        if url_reasons:

            if url not in suspicious_urls:
                suspicious_urls.append(url)

            reasons.extend(url_reasons)

    return {
        "detected": len(suspicious_urls) > 0,
        "suspicious_urls": suspicious_urls,
        "reasons": list(dict.fromkeys(reasons))
    }