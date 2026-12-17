# Modbus to REST Edge Pipeline (Simulated)

Simulated IIoT edge pipeline: a Modbus TCP slave, an edge agent that polls it every 2 seconds, and a REST receiver. 
## Demo video
https://drive.google.com/file/d/1KIY448vNVHnwEPnk72QVuwovD0JxhaDM/view?usp=sharing
If the receiver fails, the edge agent buffers data in SQLite and backfills it in FIFO order when the receiver recovers. No data loss.

## Architecture

Modbus Slave (slave.py) -> Edge Agent (edge.py) -> Receiver (receiver.py)
                                  |
                          SQLite buffer (buffer.db)

## Register Map (Holding Registers)

| Address | Doc Index | Type | Meaning |
|---|---|---|---|
| 0x0000 | 40001 | UINT16 | Machine state (0 = Idle, 1 = Running) |
| 0x0001 | 40002 | UINT16 | Cycle counter (+1 every 5 s) |
| 0x0002-0x0003 | 40003-40004 | Float32 (big-endian word order) | Tool temperature (68.5 to 85.2 C) |

## Setup

python -m venv venv
venv\Scripts\activate
pip install "pymodbus==3.6.9" flask requests

## How to Run (3 separate terminals, venv activated in each)

1. python slave.py
2. python receiver.py
3. python edge.py

## How to Test

- Slave disconnect: press Ctrl+C in the slave terminal, then run it again. The edge agent logs MODBUS ERROR and recovers on its own.
- Server failure: curl http://127.0.0.1:5000/fail/on (receiver returns HTTP 500, edge buffers to SQLite)
- Recovery: curl http://127.0.0.1:5000/fail/off (edge drains the buffer in FIFO order)

## Design Decisions

- Fixed 2 s polling using time.monotonic(), so there is no timing drift.
- 32-bit float decoded from two registers, big-endian word and byte order.
- Each payload has a UUID payload_id. The receiver ignores duplicates (idempotency).
- Capture timestamp is taken at read time, not at send time.
- While the buffer has pending rows, new data is appended to it, so the order never changes.
- Rows are deleted from the buffer only after the receiver returns HTTP 200.
- Modbus errors are caught, so the loop never crashes.
