import yaml
import json
from pathlib import Path
from scapy.all import *
from scapy.layers.inet import TCP, IP

# --- config ---
REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = REPO_ROOT / "data" / "labeled_fields"
PCAP_DIR = REPO_ROOT / "data" / "captures"
OUTPUT_FILE = REPO_ROOT / "data" / "labeled_fields"

def main():
    """ Uses YAML schema to parse PCAP files and create a labeled dataset of protocol fields
    """ 
    TCP_SCHEMA_PATH = SCHEMA_PATH / "tcp_schema.yml"
    print(f"[*] Loading protocol schema from: {TCP_SCHEMA_PATH}")
    with open(TCP_SCHEMA_PATH, 'r') as f:
        tcp_schema = yaml.safe_load(f)
    
    labeled_fields = []

    TCP_PCAP_DIR = PCAP_DIR / "tcp"
    pcap_files = list(TCP_PCAP_DIR.glob("*.pcap*"))
    print(f"[*] Found {len(pcap_files)} PCAP files to process in {TCP_PCAP_DIR}.")

    for pcap_file in pcap_files:
        print(f"    -> Processing {pcap_file.name}...")
        packets = rdpcap(str(pcap_file))

        for packet in packets:
            if not packet.haslayer(TCP) or not packet.haslayer(Raw):
                continue

            # get source and destination ip
            src_ip, dst_ip = None, None
            if packet.haslayer("IP"):
                src_ip = packet["IP"].src
                dst_ip = packet["IP"].dst
            elif packet.haslayer("IPv6"):
                src_ip = packet["IPv6"].src
                dst_ip = packet["IPv6"].dst
            else:
                continue

            # no encrypted layer -> payload = header
            payload_bytes = bytes(packet[TCP])
            message_length = len(payload_bytes)

            # create session identifier for context
            session_id = f"{src_ip}:{packet[TCP].sport}-{dst_ip}:{packet[TCP].dport}"

            for field_def in tcp_schema["fields"]:
                offset = field_def['offset']
                length = field_def['length']

                if offset + length > message_length:
                    continue

                # extract raw bytes for field
                field_bytes = payload_bytes[offset : offset + length]
                field_value_hex = field_bytes.hex()

                labeled_fields.append({
                    "field_name": field_def['name'],
                    "value_hex": field_value_hex,
                    "semantic_class": field_def['semantic_class'],
                    "session_id": session_id,
                    "message_length": message_length
                })
    
    print(f"\n[*] Extracted a total of {len(labeled_fields)} field_instances.")
    TCP_OUTPUT_FILE = OUTPUT_FILE / "tcp_fields.jsonl"
    print(f"[*] Saving labeled data to: {TCP_OUTPUT_FILE}")

    with open(TCP_OUTPUT_FILE, 'w') as f:
        for entry in labeled_fields:
            f.write(json.dumps(entry) + "\n")

    print("[+] Labeling complete!")

if __name__ == '__main__':
    main()