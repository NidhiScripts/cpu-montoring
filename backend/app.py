from flask import Flask, jsonify, render_template, request
import monitor

app = Flask(__name__)

# -------- INITIAL SETUP --------
processes = monitor.find_processes()

if not processes:
    print("Warning: No initial processes found. System will wait for activity.")
    avg_cpu, avg_mem = 0.1, 0.1 # Minimal defaults
else:
    avg_cpu, avg_mem = monitor.learn_baseline(processes)

# -------- ROUTES --------
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/data")
def data():
    # Get fresh processes each time
    fresh_processes = monitor.find_processes()
    return jsonify(
        monitor.get_process_data(fresh_processes, avg_cpu, avg_mem)
    )

@app.route("/add_process", methods=["POST"])
def add_process():
    data = request.get_json()
    name = data.get("name", "new_process")
    priority = data.get("priority")
    
    process = monitor.scheduler.add_new_process(name, priority)
    return jsonify({
        "success": True,
        "process": {
            "pid": process.pid,
            "name": process.name,
            "priority": process.priority
        }
    })

@app.route("/kill_process/<int:pid>", methods=["DELETE"])
def kill_process(pid):
    success = monitor.scheduler.kill_process(pid)
    return jsonify({"success": success})

@app.route("/change_priority", methods=["PUT"])
def change_priority():
    data = request.get_json()
    pid = data.get("pid")
    new_priority = data.get("priority")
    
    success = monitor.scheduler.change_priority(pid, new_priority)
    return jsonify({"success": success})

@app.route("/allocate_memory", methods=["POST"])
def allocate_memory():
    data = request.get_json()
    process_name = data.get("name", "new_process")
    size = data.get("size", 64)  # Default 64MB
    
    result = monitor.memory_manager.allocate_memory(process_name, size)
    if result:
        return jsonify({
            "success": True,
            "allocation": result
        })
    else:
        return jsonify({
            "success": False,
            "message": "Memory allocation failed - insufficient contiguous memory"
        })

@app.route("/deallocate_memory/<process_id>", methods=["DELETE"])
def deallocate_memory(process_id):
    success = monitor.memory_manager.deallocate_memory(process_id)
    return jsonify({"success": success})

@app.route("/request_resources", methods=["POST"])
def request_resources():
    data = request.get_json()
    process_id = data.get("process_id")
    resources = data.get("resources", {})
    
    success, message = monitor.deadlock_detector.request_resources(process_id, resources)
    return jsonify({
        "success": success,
        "message": message,
        "state": monitor.deadlock_detector.get_system_state()
    })

@app.route("/release_resources", methods=["POST"])
def release_resources():
    data = request.get_json()
    process_id = data.get("process_id")
    resources = data.get("resources", {})
    
    success, message = monitor.deadlock_detector.release_resources(process_id, resources)
    return jsonify({
        "success": success,
        "message": message,
        "state": monitor.deadlock_detector.get_system_state()
    })

@app.route("/add_deadlock_process", methods=["POST"])
def add_deadlock_process():
    data = request.get_json()
    process_id = data.get("process_id")
    max_resources = data.get("max_resources", {})
    
    monitor.deadlock_detector.add_process(process_id, max_resources)
    return jsonify({
        "success": True,
        "message": f"Process {process_id} added successfully",
        "state": monitor.deadlock_detector.get_system_state()
    })

@app.route("/simulate_deadlock", methods=["POST"])
def simulate_deadlock():
    # Create a deadlock scenario
    monitor.deadlock_detector = monitor.DeadlockDetector()
    
    # Add processes that will cause deadlock
    monitor.deadlock_detector.add_process("P1", {"R1": 2, "R2": 2})
    monitor.deadlock_detector.add_process("P2", {"R1": 2, "R2": 2})
    
    # Allocate resources to create deadlock
    monitor.deadlock_detector.request_resources("P1", {"R1": 1})
    monitor.deadlock_detector.request_resources("P2", {"R2": 1})
    
    # Now both processes will wait for each other's resources
    monitor.deadlock_detector.request_resources("P1", {"R2": 1})
    
    return jsonify({
        "success": True,
        "message": "Deadlock scenario created",
        "state": monitor.deadlock_detector.get_system_state()
    })

@app.route("/resolve_deadlock", methods=["POST"])
def resolve_deadlock():
    # Resolve deadlock by releasing resources from one process
    for process_id in list(monitor.deadlock_detector.processes.keys()):
        if monitor.deadlock_detector.allocation[process_id]:
            # Release all resources from this process
            release = monitor.deadlock_detector.allocation[process_id].copy()
            monitor.deadlock_detector.release_resources(process_id, release)
            break
    
    return jsonify({
        "success": True,
        "message": "Deadlock resolved by preempting resources",
        "state": monitor.deadlock_detector.get_system_state()
    })

if __name__ == "__main__":
    app.run(debug=True)
