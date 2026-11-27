# -*- coding: utf-8 -*-
import ipaddress
import socket
import time
from concurrent.futures import ThreadPoolExecutor

COMMON_PORTS = (80, 443, 22, 23, 8080, 8443, 8291, 8728, 8729)
_ALLOWED = [ipaddress.ip_network('100.64.0.0/10')]


def tcp_probe(host, port, timeout=1.5):
    start = time.perf_counter()
    with socket.create_connection((host, int(port)), timeout=timeout):
        return (time.perf_counter() - start) * 1000


def _allowed_net(net):
    return net.is_private or any(net.subnet_of(a) for a in _ALLOWED)


def scan_subnet(cidr, ports=COMMON_PORTS, max_hosts=254, timeout=0.35, workers=64):
    net = ipaddress.ip_network(cidr, strict=False)
    if net.version != 4 or net.num_addresses > max_hosts + 2:
        raise ValueError('الفحص مسموح لشبكات IPv4 صغيرة فقط (حتى 254 عنواناً)')
    if not _allowed_net(net):
        raise ValueError('الفحص مسموح للشبكات المحلية الخاصة فقط')

    def probe(ip):
        opened = []
        for port in ports:
            try:
                with socket.create_connection((str(ip), port), timeout=timeout):
                    opened.append(port)
            except OSError:
                pass
        return {'ip': str(ip), 'ports': opened} if opened else None

    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(probe, net.hosts()))
    return [r for r in results if r]


def classify_vendor_hint(model_text):
    s = (model_text or '').lower()
    if any(x in s for x in ('wf2409', 'n3d', 'nc21', 'nx30', 'netis')):
        return 'Netis'
    if 'tp-link' in s or 'tplink' in s or 'archer' in s:
        return 'TP-Link'
    if any(x in s for x in ('litebeam', 'powerbeam', 'nanostation', 'loco', 'airmax')):
        return 'Ubiquiti airMAX'
    if 'mikrotik' in s or 'routeros' in s:
        return 'MikroTik'
    return 'غير محدد / شركة أخرى'
