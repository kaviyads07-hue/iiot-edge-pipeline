import time, struct, json, sqlite3, uuid, requests
from pymodbus.client import ModbusTcpClient

URL = "http://127.0.0.1:5000/ingest"
BATCH = 50

client = ModbusTcpClient("127.0.0.1", port=5020, timeout=1)
db = sqlite3.connect("buffer.db")
db.execute("""CREATE TABLE IF NOT EXISTS edge_buffer(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payload_id TEXT, captured_at INTEGER, payload_json TEXT)""")
db.commit()

def read_machine():
    rr = client.read_holding_registers(0, 4, slave=1)
    if rr.isError():
        raise Exception("Modbus read error")
    state, count, hi, lo = rr.registers
    temp = struct.unpack(">f", struct.pack(">HH", hi, lo))[0]
    return {
        "payload_id": str(uuid.uuid4()),
        "device_id": "EDGE-SIM-01",
        "timestamp": int(time.time()),
        "status": "Running" if state == 1 else "Idle",
        "cycle_count": count,
        "temperature": round(temp, 2),
    }

def send(payload):
    try:
        r = requests.post(URL, json=payload, timeout=2)
        return r.status_code == 200
    except Exception:
        return False

def buffer_count():
    return db.execute("SELECT COUNT(*) FROM edge_buffer").fetchone()[0]

def save_to_buffer(p):
    db.execute("INSERT INTO edge_buffer(payload_id, captured_at, payload_json) VALUES(?,?,?)",
               (p["payload_id"], p["timestamp"], json.dumps(p)))
    db.commit()

def drain():
    rows = db.execute("SELECT id, payload_json FROM edge_buffer ORDER BY id ASC LIMIT ?",
                      (BATCH,)).fetchall()
    for row_id, pj in rows:
        if send(json.loads(pj)):
            db.execute("DELETE FROM edge_buffer WHERE id=?", (row_id,))
            db.commit()
            print(" drained id", row_id)
        else:
            return False
    return True

next_poll = time.monotonic()
while True:
    try:
        if not client.connected:
            client.connect()
        payload = read_machine()
        if buffer_count() > 0:
            save_to_buffer(payload)
            print("BUFFERED (draining), pending:", buffer_count())
            drain()
        elif send(payload):
            print("SENT:", payload["timestamp"], payload["cycle_count"])
        else:
            save_to_buffer(payload)
            print("SERVER DOWN -> BUFFERED, pending:", buffer_count())
    except Exception as e:
        print("MODBUS ERROR:", e)
        client.close()
    next_poll += 2
    time.sleep(max(0, next_poll - time.monotonic()))
