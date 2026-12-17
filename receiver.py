from flask import Flask, request, jsonify

app = Flask(__name__)
fail_mode = False
seen = set()

@app.route("/ingest", methods=["POST"])
def ingest():
    if fail_mode:
        return jsonify({"error": "simulated failure"}), 500
    data = request.get_json()
    pid = data["payload_id"]
    if pid in seen:
        print("DUPLICATE ignored:", pid)
        return jsonify({"status": "duplicate"}), 200
    seen.add(pid)
    print("RECEIVED:", data["timestamp"], data["cycle_count"], data["temperature"])
    return jsonify({"status": "ok"}), 200

@app.route("/fail/on")
def fail_on():
    global fail_mode
    fail_mode = True
    print(">>> FAIL MODE ON")
    return "fail on"

@app.route("/fail/off")
def fail_off():
    global fail_mode
    fail_mode = False
    print(">>> FAIL MODE OFF")
    return "fail off"

app.run(port=5000)
