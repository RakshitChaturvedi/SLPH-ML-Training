from scapy.all import *
from scapy.layers.l2 import Dot1Q
from scapy.layers.inet6 import *
from scapy.layers.inet import *
import random

packets = []

# 1) Bad checksum
for i in range(20000):
    pkt = IP(dst="192.168.0.1")/ICMP()
    pkt[ICMP].chksum = 0x1234   # force bad checksum
    packets.append(pkt)

# 2) Invalid ICMP type/code
for i in range(20000):
    pkt = IP(dst="192.168.0.1")/ICMP(type=255, code=255)/Raw(load="BADTYPE")
    packets.append(pkt)

# 3) Truncated ICMP (shorter than minimum header size)
for i in range(20000):
    raw_bytes = b"\x08" + bytes(random.getrandbits(8) for _ in range(2))  # incomplete header
    pkt = IP(dst="192.168.0.1")/Raw(load=raw_bytes)
    packets.append(pkt)

# 4) Oversized ICMP payload
for i in range(20000):
    payload = b"A" * 2000  # unusually large
    pkt = IP(dst="192.168.0.1")/ICMP()/payload
    packets.append(pkt)

# 5) Bad IP header with ICMP
for i in range(20000):
    pkt = Ether()/IP(version=7, dst="192.168.0.1")/ICMP()  # invalid version
    packets.append(pkt)

# Save all malformed ICMP
wrpcap("05_icmp_malformed.pcap", packets)

print("Generated", len(packets), "malformed ICMP packets")




