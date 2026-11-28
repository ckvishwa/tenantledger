import ipaddress
import json
import logging
import secrets
import socket
import time
from urllib.parse import urlsplit

import requests

from ..extensions import db
from ..models import Webhook
from .signing import sign_payload

log = logging.getLogger(__name__)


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

    for *_, sockaddr in addresses:
        ip = ipaddress.ip_address(sockaddr[0])
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global:
            raise UnsafeURL("host resolves to a non-public address")


def deliver_webhook(hook, event, payload):
    # Re-checked at send time: the DNS answer may have changed since registration.
    validate_webhook_url(hook.url)

    body = json.dumps({"event": event, "data": payload}, separators=(",", ":")).encode()
    timestamp = str(int(time.time()))
    nonce = secrets.token_hex(16)
    headers = {
        "Content-Type": "application/json",
        "X-TenantLedger-Timestamp": timestamp,
        "X-TenantLedger-Nonce": nonce,
        "X-TenantLedger-Signature": sign_payload(hook.secret, timestamp, nonce, body),
    }
    response = requests.post(hook.url, data=body, headers=headers, timeout=5, allow_redirects=False)
    return response.status_code


def notify_tenant(tenant_id, event, payload):
    # Delivered inline for now; a queue is the obvious next step if volume grows.
    hooks = db.session.scalars(db.select(Webhook).where(Webhook.tenant_id == tenant_id))
    for hook in hooks:
        try:
            deliver_webhook(hook, event, payload)
        except (requests.RequestException, UnsafeURL) as exc:
            log.warning("webhook %s delivery failed: %s", hook.id, exc)
