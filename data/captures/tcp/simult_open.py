import socket, threading, time, subprocess, random, os

# ====== CONFIG ======
N_ITER = 10000                # number of simultaneous opens
DELAY_RANGE = (0.0, 0.01)     # random jitter between attempts
CAP_FILE = "14_simultaneous_open.pcap"
PORT_A, PORT_B = 50000, 50001
# =====================

def endpoint(name, bind_addr, connect_addr):
    """Attempt one simultaneous open cycle"""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(bind_addr)
    time.sleep(random.uniform(*DELAY_RANGE))
    try:
        s.connect(connect_addr)
        s.sendall(f"Ping from {name}".encode())
        data = s.recv(64)
        print(f"[{name}] success, got: {data}")
    except ConnectionRefusedError:
        # normal for many cycles — race condition
        pass
    finally:
        s.close()

def run_cycle(i):
    """Spawn two endpoints trying to connect simultaneously"""
    tA = threading.Thread(target=endpoint, args=('A', ('127.0.0.1', PORT_A), ('127.0.0.1', PORT_B)))
    tB = threading.Thread(target=endpoint, args=('B', ('127.0.0.1', PORT_B), ('127.0.0.1', PORT_A)))
    tA.start(); tB.start()
    tA.join(); tB.join()
    if i % 100 == 0:
        print(f"Cycle {i} done")

# Start tcpdump first
print("[*] Starting tcpdump...")
tcpdump = subprocess.Popen(
    ["sudo", "tcpdump", "-i", "lo", "-s", "0", "-w", CAP_FILE,
     "tcp", "port", str(PORT_A), "or", "tcp", "port", str(PORT_B)]
)
time.sleep(1)

print(f"[*] Running {N_ITER} simultaneous open attempts...")
for i in range(N_ITER):
    run_cycle(i)
    time.sleep(0.001)

time.sleep(1)
tcpdump.terminate()
time.sleep(0.5)
print(f"[+] Done. Capture saved to {os.path.abspath(CAP_FILE)}")

