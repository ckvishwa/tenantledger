import ipaddress
import json
import logging
import secrets
import socket
import time
from urllib.parse import urlsplit, urlunsplit

import requests

from ..extensions import db
from ..models import Tenant, Webhook
from .signing import sign_payload

log = logging.getLogger(__name__)

# One pooled session is reused across all outbound webhook deliveries.
_SESSION = requests.Session()


class UnsafeURL(ValueError):
    pass


def validate_webhook_url(url):
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise UnsafeURL("url must be http(s) with a host")
    if parts.username or parts.password:
        raise UnsafeURL("credentials in the url are not allowed")
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
        addresses = socket.getaddrinfo(parts.hostname, port, proto=socket.IPPROTO_TCP)
    except (ValueError, socket.gaierror):
        raise UnsafeURL("host does not resolve")

    safe_ip = None
    for *_, sockaddr in addresses:
        ip = ipaddress.ip_address(sockaddr[0])
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global:
            raise UnsafeURL("host resolves to a non-public address")
        if safe_ip is None:
            safe_ip = ip
    return safe_ip


def deliver_webhook(hook, event, payload, verify=True):
    # Validate and resolve once, then send to that exact IP. Connecting to a
    # freshly resolved hostname would let the DNS answer change between the check
    # and the request (DNS rebinding), so we pin the connection to safe_ip.
    safe_ip = validate_webhook_url(hook.url)
    parts = urlsplit(hook.url)
    ip_literal = f"[{safe_ip}]" if safe_ip.version == 6 else str(safe_ip)
    authority = ip_literal if parts.port is None else f"{ip_literal}:{parts.port}"
    host_header = parts.hostname if parts.port is None else f"{parts.hostname}:{parts.port}"
    pinned_url = urlunsplit((parts.scheme, authority, parts.path or "/", parts.query, ""))

    body = json.dumps({"event": event, "data": payload}, separators=(",", ":")).encode()
    timestamp = str(int(time.time()))
    nonce = secrets.token_hex(16)
    headers = {
        "Host": host_header,
        "Content-Type": "application/json",
        "X-TenantLedger-Timestamp": timestamp,
        "X-TenantLedger-Nonce": nonce,
        "X-TenantLedger-Signature": sign_payload(hook.secret, timestamp, nonce, body),
    }
    response = _SESSION.post(pinned_url, data=body, headers=headers, timeout=5, allow_redirects=False, verify=verify)
    return response.status_code


def notify_tenant(tenant_id, event, payload):
    # Delivered inline for now; a queue is the obvious next step if volume grows.
    tenant = db.session.get(Tenant, tenant_id)
    verify = not (tenant is not None and tenant.allow_self_signed_tls)
    hooks = db.session.scalars(db.select(Webhook).where(Webhook.tenant_id == tenant_id))
    for hook in hooks:
        try:
            deliver_webhook(hook, event, payload, verify=verify)
        except (requests.RequestException, UnsafeURL) as exc:
            log.warning("webhook %s delivery failed: %s", hook.id, exc)
