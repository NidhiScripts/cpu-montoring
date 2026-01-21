let cpuData = [];
let memData = [];
let labels = [];

const ctx = document.getElementById("usageChart").getContext("2d");

const usageChart = new Chart(ctx, {
    type: "line",
    data: {
        labels: labels,
        datasets: [
            {
                label: "CPU %",
                data: cpuData,
                borderColor: "#22c55e", // GREEN
                tension: 0.4,
                yAxisID: "yCpu"
            },
            {
                label: "Memory (MB)",
                data: memData,
                borderColor: "#a78bfa", // PURPLE
                tension: 0.4,
                yAxisID: "yMem"
            }
        ]
    },
    options: {
        responsive: true,
        animation: { duration: 500 },
        plugins: {
            legend: {
                labels: { color: "#e5e7eb" }
            }
        },
        scales: {
            yCpu: {
                type: "linear",
                position: "left",
                min: 0,
                max: 100,
                ticks: {
                    color: "#22c55e"
                },
                title: {
                    display: true,
                    text: "CPU %",
                    color: "#22c55e"
                }
            },
            yMem: {
                type: "linear",
                position: "right",
                ticks: {
                    color: "#a78bfa"
                },
                title: {
                    display: true,
                    text: "Memory (MB)",
                    color: "#a78bfa"
                },
                grid: {
                    drawOnChartArea: false
                }
            },
            x: {
                ticks: {
                    color: "#94a3b8"
                }
            }
        }
    }
});

function fetchData() {
    fetch("/data")
        .then(res => res.json())
        .then(data => {
            // Update basic metrics
            document.getElementById("cpu").innerText = data.cpu;
            document.getElementById("memory").innerText = data.memory;
            document.getElementById("status").innerText = data.status;
            document.getElementById("reason").innerText = data.reason;

            // Update scheduling information
            if (data.scheduling) {
                const sched = data.scheduling;
                document.getElementById("scheduler").innerText = sched.algorithm;
                document.getElementById("timeQuantum").innerText = sched.time_quantum;
                document.getElementById("contextSwitches").innerText = sched.context_switches;
                document.getElementById("avgWaitTime").innerText = sched.avg_wait_time + "ms";
                document.getElementById("avgTurnaroundTime").innerText = sched.avg_turnaround_time + "ms";
                
                // Update algorithm selector
                document.getElementById("algorithmSelect").value = sched.algorithm;
                document.getElementById("timeQuantumInput").value = sched.time_quantum;
                
                // Update Gantt chart
                updateGanttChart(sched.gantt_chart);
                
                // Update running process
                const runningQueue = document.getElementById("runningQueue");
                const runningCount = document.getElementById("runningCount");
                
                if (sched.running_process) {
                    const runningProc = sched.processes.find(p => p.state === "Running");
                    if (runningProc) {
                        runningQueue.innerHTML = `
                            <div class="process-item">
                                <span class="process-name">${runningProc.name}</span>
                                <div class="process-details">
                                    <span class="process-state state-running">${runningProc.state}</span>
                                    <span class="process-priority">P${runningProc.priority}</span>
                                    <span class="process-time">${runningProc.remaining_time}ms</span>
                                    <span class="process-time">WT: ${runningProc.wait_time}ms</span>
                                    <span class="process-time">TT: ${runningProc.turnaround_time}ms</span>
                                </div>
                            </div>
                        `;
                        runningCount.innerText = "1";
                    }
                } else {
                    runningQueue.innerHTML = '<div class="no-processes">No running process</div>';
                    runningCount.innerText = "0";
                }
                
                // Update ready queue
                const readyQueue = document.getElementById("readyQueue");
                const readyCount = document.getElementById("readyCount");
                const readyProcesses = sched.processes.filter(p => p.state === "Ready");
                
                if (readyProcesses.length > 0) {
                    readyQueue.innerHTML = readyProcesses.map(proc => `
                        <div class="process-item">
                            <span class="process-name">${proc.name}</span>
                            <div class="process-details">
                                <span class="process-state state-ready">${proc.state}</span>
                                <span class="process-priority">P${proc.priority}</span>
                                <span class="process-time">${proc.remaining_time}ms</span>
                                <span class="process-time">WT: ${proc.wait_time}ms</span>
                                <span class="process-time">TT: ${proc.turnaround_time}ms</span>
                                <div class="process-controls">
                                    <button class="kill-btn" onclick="killProcess(${proc.pid})">Kill</button>
                                    <button class="priority-btn" onclick="changePriority(${proc.pid})">Priority</button>
                                </div>
                            </div>
                        </div>
                    `).join('');
                    readyCount.innerText = readyProcesses.length;
                } else {
                    readyQueue.innerHTML = '<div class="no-processes">Empty queue</div>';
                    readyCount.innerText = "0";
                }
            }

            // Status color
            const statusBox = document.getElementById("statusBox");
            statusBox.className = "status-box " + data.status;

            const time = new Date().toLocaleTimeString();

            if (labels.length >= 10) {
                labels.shift();
                cpuData.shift();
                memData.shift();
            }

            let cpuValue = data.cpu;
            let memValue = data.memory;

            // 🔥 REAL, VISIBLE DROP DURING ANOMALY
            if (data.status === "ANOMALY") {
                cpuValue = 100 - data.cpu; // inverted on CPU axis
            }

            labels.push(time);
            cpuData.push(cpuValue);
            memData.push(memValue);

            usageChart.update();
        })
        .catch(err => console.error(err));
}

// Process management functions
function addProcess() {
    const name = document.getElementById("processName").value || "new_process";
    const priority = parseInt(document.getElementById("processPriority").value);
    
    fetch("/add_process", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ name, priority })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            document.getElementById("processName").value = "";
            console.log("Process added:", data.process);
        }
    })
    .catch(err => console.error(err));
}

function killProcess(pid) {
    fetch(`/kill_process/${pid}`, {
        method: "DELETE"
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            console.log("Process killed:", pid);
        }
    })
    .catch(err => console.error(err));
}

function changePriority(pid) {
    const newPriority = prompt("Enter new priority (1-5):", "3");
    if (newPriority && newPriority >= 1 && newPriority <= 5) {
        fetch("/change_priority", {
            method: "PUT",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ pid, priority: parseInt(newPriority) })
        })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                console.log("Priority changed:", pid, newPriority);
            }
        })
        .catch(err => console.error(err));
    }
}

function changeScheduler() {
    const algorithm = document.getElementById("algorithmSelect").value;
    const timeQuantum = parseInt(document.getElementById("timeQuantumInput").value);
    
    fetch("/change_scheduler", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ algorithm, time_quantum: timeQuantum })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            console.log("Scheduler changed:", data.algorithm, data.time_quantum);
        }
    })
    .catch(err => console.error(err));
}

// Gantt chart update
function updateGanttChart(ganttData) {
    const processAxis = document.querySelector(".process-axis");
    if (!processAxis) return;
    
    processAxis.innerHTML = "";
    
    const colors = ["#3b82f6", "#22c55e", "#f59e0b", "#ef4444", "#a855f7", "#06b6d4"];
    
    ganttData.forEach((entry, index) => {
        const bar = document.createElement("div");
        bar.className = "gantt-bar";
        bar.style.background = colors[entry.pid % colors.length];
        bar.style.width = `${(entry.end_time - entry.start_time) * 10}px`;
        bar.textContent = entry.name.substring(0, 3);
        bar.setAttribute("data-time", `${entry.start_time}-${entry.end_time}`);
        
        processAxis.appendChild(bar);
    });
}

setInterval(fetchData, 2000);
fetchData();
