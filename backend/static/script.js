let cpuData = [];
let memData = [];
let labels = [];

const ctx = document.getElementById("usageChart").getContext("2d");
let lastAlertLevel = 'normal';

const usageChart = new Chart(ctx, {
    type: "line",
    data: {
        labels: labels,
        datasets: [
            {
                label: "CPU %",
                data: cpuData,
                borderColor: "#667eea",
                backgroundColor: "rgba(102, 126, 234, 0.1)",
                tension: 0.4,
                yAxisID: "yCpu",
                borderWidth: 3
            },
            {
                label: "Memory (MB)",
                data: memData,
                borderColor: "#f093fb",
                backgroundColor: "rgba(240, 147, 251, 0.1)",
                tension: 0.4,
                yAxisID: "yMem",
                borderWidth: 3
            }
        ]
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 500 },
        plugins: {
            legend: {
                labels: {
                    color: "#4a5568",
                    font: { size: 12, weight: '500' }
                }
            }
        },
        scales: {
            yCpu: {
                type: "linear",
                position: "left",
                min: 0,
                max: 100,
                ticks: {
                    color: "#667eea",
                    font: { size: 11 }
                },
                title: {
                    display: true,
                    text: "CPU %",
                    color: "#667eea",
                    font: { size: 12, weight: '600' }
                },
                grid: {
                    color: "rgba(0, 0, 0, 0.05)"
                }
            },
            yMem: {
                type: "linear",
                position: "right",
                ticks: {
                    color: "#f093fb",
                    font: { size: 11 }
                },
                title: {
                    display: true,
                    text: "Memory (MB)",
                    color: "#f093fb",
                    font: { size: 12, weight: '600' }
                },
                grid: {
                    drawOnChartArea: false
                }
            },
            x: {
                ticks: {
                    color: "#718096",
                    font: { size: 10 }
                },
                grid: {
                    color: "rgba(0, 0, 0, 0.05)"
                }
            }
        }
    }
});

async function fetchData() {
    try {
        const response = await fetch('/data');
        const data = await response.json();

        // Debug: Show what we received
        console.log('Full data received:', data);
        const debugInfo = document.getElementById('debugInfo');
        if (debugInfo) {
            debugInfo.innerHTML = 'Data received: ' + JSON.stringify(data).substring(0, 500) + '...';
        }

        // Update basic metrics
        const cpuEl = document.getElementById("cpu");
        const memEl = document.getElementById("memory");
        const statusEl = document.getElementById("status");
        const reasonEl = document.getElementById("reason");

        if (cpuEl) cpuEl.innerText = data.cpu;
        if (memEl) memEl.innerText = data.memory;
        if (statusEl) statusEl.innerText = data.status;
        if (reasonEl) reasonEl.innerText = data.reason;

        // Update progress bars
        const cpuProgress = document.getElementById("cpuProgress");
        const memProgress = document.getElementById("memoryProgress");
        if (cpuProgress) cpuProgress.style.width = data.cpu + '%';
        if (memProgress) memProgress.style.width = (data.memory / 10.24) + '%'; // Assuming 1024MB scale

        // Handle alert level changes and trigger notifications
        if (data.alert_level && data.alert_level !== lastAlertLevel) {
            const statusCard = statusEl ? statusEl.closest('.metric-card') : null;
            if (statusCard) {
                // Remove all alert classes
                statusCard.classList.remove('normal', 'warning', 'critical');
                statusCard.classList.add(data.alert_level);
            }

            // Trigger toast notification for alert changes
            if (data.alert_level === 'critical') {
                showToast('Critical Alert', data.reason, 'critical', 10000);
            } else if (data.alert_level === 'warning') {
                showToast('System Warning', data.reason, 'warning', 7000);
            } else if (lastAlertLevel !== 'normal' && data.alert_level === 'normal') {
                showToast('System Normalized', 'System performance has returned to normal levels', 'normal', 4000);
            }

            lastAlertLevel = data.alert_level;
        }

        // Update deadlock detection information
        if (data.deadlock_detection) {
            const deadlock = data.deadlock_detection;
            const deadlockStatus = document.getElementById("deadlockStatus");
            const deadlockChange = document.getElementById("deadlockChange");
            const deadlockCard = deadlockStatus ? deadlockStatus.closest('.metric-card') : null;

            if (deadlockStatus && deadlockChange) {
                if (deadlock.deadlock_detected) {
                    deadlockStatus.innerText = "DEADLOCK";
                    deadlockChange.innerHTML = '<i class="fas fa-exclamation-triangle"></i><span>Unsafe</span>';
                    if (deadlockCard) {
                        deadlockCard.classList.remove('safe');
                        deadlockCard.classList.add('deadlock-alert');
                    }
                } else if (deadlock.safe_state) {
                    deadlockStatus.innerText = "SAFE";
                    deadlockChange.innerHTML = '<i class="fas fa-shield-alt"></i><span>Safe</span>';
                    if (deadlockCard) {
                        deadlockCard.classList.add('safe');
                        deadlockCard.classList.remove('deadlock-alert');
                    }
                } else {
                    deadlockStatus.innerText = "UNSAFE";
                    deadlockChange.innerHTML = '<i class="fas fa-exclamation-triangle"></i><span>Unsafe</span>';
                    if (deadlockCard) {
                        deadlockCard.classList.remove('safe');
                        deadlockCard.classList.remove('deadlock-alert');
                    }
                }
            }

            // Update deadlock metrics
            const systemStateEl = document.getElementById("systemState");
            if (systemStateEl) systemStateEl.innerText = deadlock.safe_state ? "Safe" : "Unsafe";

            const available = deadlock.available_resources;
            const availableText = Object.entries(available)
                .map(([res, count]) => `${res}: ${count}`)
                .join(", ");
            const availableResourcesEl = document.getElementById("availableResources");
            if (availableResourcesEl) availableResourcesEl.innerText = availableText;

            const activeDeadlockProcessesEl = document.getElementById("activeDeadlockProcesses");
            if (activeDeadlockProcessesEl) activeDeadlockProcessesEl.innerText = Object.keys(deadlock.processes).length;

            const bankerStatusEl = document.getElementById("bankerStatus");
            if (bankerStatusEl) bankerStatusEl.innerText = deadlock.safe_state ? "Active" : "Blocked";

            // Update Resource Allocation Graph
            updateResourceAllocationGraph(deadlock.resource_allocation_graph);

            // Update resource table
            updateResourceTable(deadlock.processes);
        }

        // Update analytics
        if (typeof updateAnalytics === 'function') updateAnalytics(data);

        // Update process list
        if (data.processes) {
            updateProcessList(data.processes);
        }

        // Update AI insights
        if (data.ai_insights && typeof updateAIInsights === 'function') {
            updateAIInsights(data.ai_insights);
        }

        // Update memory management information
        if (data.memory_management) {
            const mem = data.memory_management;
            const memStrategyEl = document.getElementById("memoryStrategy");
            if (memStrategyEl) memStrategyEl.innerText = mem.strategy;

            const totalMemEl = document.getElementById("totalMemory");
            if (totalMemEl) totalMemEl.innerText = mem.total_size + " MB";

            const usedMemEl = document.getElementById("usedMemory");
            if (usedMemEl) usedMemEl.innerText = mem.used_memory + " MB";

            const freeMemEl = document.getElementById("freeMemory");
            if (freeMemEl) freeMemEl.innerText = mem.free_memory + " MB";

            const internalFragEl = document.getElementById("internalFragmentation");
            if (internalFragEl) internalFragEl.innerText = mem.internal_fragmentation + " MB";

            const externalFragEl = document.getElementById("externalFragmentation");
            if (externalFragEl) externalFragEl.innerText = mem.external_fragmentation + " MB";

            // Update strategy selector
            const strategySelect = document.getElementById("allocationStrategy");
            if (strategySelect) strategySelect.value = mem.strategy;

            const allocStrategySelect = document.getElementById("allocStrategy");
            if (allocStrategySelect) allocStrategySelect.value = mem.strategy;

            // Update memory blocks visualization
            updateMemoryBlocks(mem.blocks);

            // Update fragmentation info
            const fragInfoEl = document.getElementById("fragmentationInfo");
            if (fragInfoEl) {
                const totalFrag = mem.internal_fragmentation + mem.external_fragmentation;
                fragInfoEl.innerText = totalFrag > 0 ? `${totalFrag}MB Frag` : 'Optimal';
            }
        }

        // Update scheduling information
        if (data.scheduling) {
            const sched = data.scheduling;
            const schedulerEl = document.getElementById("scheduler");
            if (schedulerEl) schedulerEl.innerText = sched.algorithm;

            const timeQuantumEl = document.getElementById("timeQuantum");
            if (timeQuantumEl) timeQuantumEl.innerText = sched.time_quantum + "ms";

            const contextSwitchesEl = document.getElementById("contextSwitches");
            if (contextSwitchesEl) contextSwitchesEl.innerText = sched.context_switches;

            const avgWaitTimeEl = document.getElementById("avgWaitTime");
            if (avgWaitTimeEl) avgWaitTimeEl.innerText = sched.avg_wait_time + "ms";

            const avgTurnaroundTimeEl = document.getElementById("avgTurnaroundTime");
            if (avgTurnaroundTimeEl) avgTurnaroundTimeEl.innerText = sched.avg_turnaround_time + "ms";

            const completedProcessesEl = document.getElementById("completedProcesses");
            if (completedProcessesEl) completedProcessesEl.innerText = sched.completed_processes;

            const activeProcessesEl = document.getElementById("activeProcesses");
            if (activeProcessesEl) activeProcessesEl.innerText = sched.ready_queue_size + (sched.running_process ? 1 : 0);

            // Update algorithm selector
            const algoSelect = document.getElementById("algorithmSelect");
            if (algoSelect) algoSelect.value = sched.algorithm;

            const tqInput = document.getElementById("timeQuantumInput");
            if (tqInput) tqInput.value = sched.time_quantum;

            // Update Gantt chart
            updateGanttChart(sched.gantt_chart);

            // Update running process
            const runningQueue = document.getElementById("runningQueue");
            if (runningQueue) {
                if (sched.running_process) {
                    const runningProc = sched.processes.find(p => p.state === "Running");
                    if (runningProc) {
                        runningQueue.innerHTML = `
                            <div class="process-item">
                                <div class="process-header">
                                    <span class="process-name">${runningProc.name}</span>
                                    <div class="process-controls">
                                        <button class="kill-btn" onclick="killProcess(${runningProc.pid})">Kill</button>
                                        <button class="priority-btn" onclick="changePriority(${runningProc.pid})">Priority</button>
                                    </div>
                                </div>
                                <div class="process-details">
                                    <div class="process-detail">
                                        <span class="process-state state-running">${runningProc.state}</span>
                                    </div>
                                    <div class="process-detail">
                                        <i class="fas fa-flag"></i>
                                        <span>P${runningProc.priority}</span>
                                    </div>
                                    <div class="process-detail">
                                        <i class="fas fa-clock"></i>
                                        <span>${runningProc.remaining_time}ms</span>
                                    </div>
                                    <div class="process-detail">
                                        <i class="fas fa-hourglass-half"></i>
                                        <span>WT: ${runningProc.wait_time}ms</span>
                                    </div>
                                    <div class="process-detail">
                                        <i class="fas fa-sync"></i>
                                        <span>TT: ${runningProc.turnaround_time}ms</span>
                                    </div>
                                </div>
                            </div>
                        `;
                    }
                } else {
                    runningQueue.innerHTML = `
                        <div class="empty-state">
                            <i class="fas fa-pause-circle"></i>
                            <span>No running process</span>
                        </div>
                    `;
                }
            }

            // Update ready queue
            const readyQueue = document.getElementById("readyQueue");
            if (readyQueue) {
                const readyProcesses = sched.processes.filter(p => p.state === "Ready");

                if (readyProcesses.length > 0) {
                    readyQueue.innerHTML = readyProcesses.map(proc => `
                        <div class="process-item">
                            <div class="process-header">
                                <span class="process-name">${proc.name}</span>
                                <div class="process-controls">
                                    <button class="kill-btn" onclick="killProcess(${proc.pid})">Kill</button>
                                    <button class="priority-btn" onclick="changePriority(${proc.pid})">Priority</button>
                                </div>
                            </div>
                            <div class="process-details">
                                <div class="process-detail">
                                    <span class="process-state state-ready">${proc.state}</span>
                                </div>
                                <div class="process-detail">
                                    <i class="fas fa-flag"></i>
                                    <span>P${proc.priority}</span>
                                </div>
                                <div class="process-detail">
                                    <i class="fas fa-clock"></i>
                                    <span>${proc.remaining_time}ms</span>
                                </div>
                                <div class="process-detail">
                                    <i class="fas fa-hourglass-half"></i>
                                    <span>WT: ${proc.wait_time}ms</span>
                                </div>
                                <div class="process-detail">
                                    <i class="fas fa-sync"></i>
                                    <span>TT: ${proc.turnaround_time}ms</span>
                                </div>
                            </div>
                        </div>
                    `).join('');
                } else {
                    readyQueue.innerHTML = `
                        <div class="empty-state">
                            <i class="fas fa-hourglass-half"></i>
                            <span>Empty queue</span>
                        </div>
                    `;
                }
            }
        }

        // Update status badge
        const statusBox = document.getElementById("statusBox");
        if (statusBox) statusBox.className = "status-badge " + data.status;

        // Update chart
        const time = new Date().toLocaleTimeString();
        if (labels.length >= 10) {
            labels.shift();
            cpuData.shift();
            memData.shift();
        }

        labels.push(time);
        cpuData.push(data.cpu);
        memData.push(data.memory);
        usageChart.update();

    } catch (error) {
        console.error('Error fetching data:', error);
    }
}

// Deadlock detection functions
function showResourceModal() {
    document.getElementById('resourceModal').classList.add('show');
}

function hideResourceModal() {
    document.getElementById('resourceModal').classList.remove('show');
    document.getElementById('resourceProcessId').value = '';
    document.getElementById('resourceR1').value = '0';
    document.getElementById('resourceR2').value = '0';
    document.getElementById('resourceR3').value = '0';
    document.getElementById('resourceR4').value = '0';
}

function requestResources() {
    const processId = document.getElementById("resourceProcessId").value;
    const resources = {
        "R1": parseInt(document.getElementById("resourceR1").value) || 0,
        "R2": parseInt(document.getElementById("resourceR2").value) || 0,
        "R3": parseInt(document.getElementById("resourceR3").value) || 0,
        "R4": parseInt(document.getElementById("resourceR4").value) || 0
    };

    if (!processId) {
        showNotification('Please enter a process ID', 'error');
        return;
    }

    fetch("/request_resources", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ process_id: processId, resources })
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                hideResourceModal();
                showNotification(data.message, 'success');
            } else {
                showNotification(data.message, 'error');
            }
        })
        .catch(err => {
            console.error(err);
            showNotification('Failed to request resources', 'error');
        });
}

function releaseResources(processId) {
    // Release all resources for the process
    fetch("/release_resources", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            process_id: processId,
            resources: { "R1": 999, "R2": 999, "R3": 999, "R4": 999 } // Release all
        })
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                showNotification(`Resources released for ${processId}`, 'success');
            } else {
                showNotification(data.message, 'error');
            }
        })
        .catch(err => {
            console.error(err);
            showNotification('Failed to release resources', 'error');
        });
}

function simulateDeadlock() {
    fetch("/simulate_deadlock", {
        method: "POST"
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                showNotification(data.message, 'warning');
            }
        })
        .catch(err => {
            console.error(err);
            showNotification('Failed to simulate deadlock', 'error');
        });
}

function resolveDeadlock() {
    fetch("/resolve_deadlock", {
        method: "POST"
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                showNotification(data.message, 'success');
            }
        })
        .catch(err => {
            console.error(err);
            showNotification('Failed to resolve deadlock', 'error');
        });
}

// Resource Allocation Graph visualization
function updateResourceAllocationGraph(graphData) {
    const container = document.getElementById("ragContainer");
    container.innerHTML = "";

    const nodes = graphData.nodes;
    const edges = graphData.edges;

    // Position nodes in a circle layout
    const centerX = container.offsetWidth / 2;
    const centerY = container.offsetHeight / 2;
    const radius = Math.min(centerX, centerY) - 60;

    const nodePositions = {};

    // Create nodes
    nodes.forEach((node, index) => {
        const angle = (2 * Math.PI * index) / nodes.length;
        const x = centerX + radius * Math.cos(angle);
        const y = centerY + radius * Math.sin(angle);

        nodePositions[node.id] = { x, y };

        const nodeElement = document.createElement("div");
        nodeElement.className = `rag-node ${node.type}`;
        nodeElement.style.left = `${x - (node.type === 'resource' ? 40 : 30)}px`;
        nodeElement.style.top = `${y - (node.type === 'resource' ? 40 : 30)}px`;
        nodeElement.innerHTML = node.label.replace(/\n/g, '<br>');
        nodeElement.title = node.label;

        container.appendChild(nodeElement);
    });

    // Create edges
    edges.forEach(edge => {
        const fromPos = nodePositions[edge.from];
        const toPos = nodePositions[edge.to];

        if (fromPos && toPos) {
            const edgeElement = document.createElement("div");
            edgeElement.className = `rag-edge ${edge.type}`;

            const dx = toPos.x - fromPos.x;
            const dy = toPos.y - fromPos.y;
            const distance = Math.sqrt(dx * dx + dy * dy);
            const angle = Math.atan2(dy, dx) * 180 / Math.PI;

            edgeElement.style.width = `${distance}px`;
            edgeElement.style.left = `${fromPos.x}px`;
            edgeElement.style.top = `${fromPos.y}px`;
            edgeElement.style.transform = `rotate(${angle}deg)`;

            container.appendChild(edgeElement);

            // Add edge label
            const labelElement = document.createElement("div");
            labelElement.className = "rag-label";
            labelElement.textContent = edge.count;
            labelElement.style.left = `${fromPos.x + dx / 2 - 10}px`;
            labelElement.style.top = `${fromPos.y + dy / 2 - 10}px`;

            container.appendChild(labelElement);
        }
    });
}

// Resource table update
function updateResourceTable(processes) {
    const tbody = document.getElementById("resourceTableBody");
    tbody.innerHTML = "";

    Object.entries(processes).forEach(([processId, processData]) => {
        const row = document.createElement("tr");

        const allocated = processData.allocation;
        const need = processData.need;
        const maximum = processData.maximum;

        const formatResources = (resources) => {
            return Object.entries(resources)
                .filter(([res, count]) => count > 0)
                .map(([res, count]) => `<span class="resource-badge allocated">${res}:${count}</span>`)
                .join('') || '<span class="text-muted">None</span>';
        };

        const formatNeed = (resources) => {
            return Object.entries(resources)
                .filter(([res, count]) => count > 0)
                .map(([res, count]) => `<span class="resource-badge need">${res}:${count}</span>`)
                .join('') || '<span class="text-muted">None</span>';
        };

        const formatMax = (resources) => {
            return Object.entries(resources)
                .filter(([res, count]) => count > 0)
                .map(([res, count]) => `<span class="resource-badge max">${res}:${count}</span>`)
                .join('') || '<span class="text-muted">None</span>';
        };

        row.innerHTML = `
            <td><strong>${processId}</strong></td>
            <td>${formatResources(allocated)}</td>
            <td>${formatNeed(need)}</td>
            <td>${formatMax(maximum)}</td>
            <td>
                <div class="resource-actions">
                    <button class="release-btn" onclick="releaseResources('${processId}')">Release</button>
                </div>
            </td>
        `;

        tbody.appendChild(row);
    });
}

// Memory management functions
function showAllocateModal() {
    document.getElementById('allocateModal').classList.add('show');
}

function hideAllocateModal() {
    document.getElementById('allocateModal').classList.remove('show');
    document.getElementById('allocProcessName').value = '';
    document.getElementById('allocMemorySize').value = '64';
}

function allocateMemory() {
    const name = document.getElementById("allocProcessName").value || "new_process";
    const size = parseInt(document.getElementById("allocMemorySize").value);
    const strategy = document.getElementById("allocStrategy").value;

    // First change strategy if different
    if (strategy !== document.getElementById("allocationStrategy").value) {
        changeMemoryStrategy(strategy);
    }

    fetch("/allocate_memory", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ name, size })
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                hideAllocateModal();
                showNotification(`Memory allocated successfully to ${data.allocation.process_id}`, 'success');
            } else {
                showNotification(data.message, 'error');
            }
        })
        .catch(err => {
            console.error(err);
            showNotification('Failed to allocate memory', 'error');
        });
}

function deallocateMemory(processId) {
    if (confirm(`Are you sure you want to deallocate memory for ${processId}?`)) {
        fetch(`/deallocate_memory/${processId}`, {
            method: "DELETE"
        })
            .then(res => res.json())
            .then(data => {
                if (data.success) {
                    showNotification(`Memory deallocated for ${processId}`, 'success');
                }
            })
            .catch(err => {
                console.error(err);
                showNotification('Failed to deallocate memory', 'error');
            });
    }
}

function changeMemoryStrategy() {
    const strategy = document.getElementById("allocationStrategy").value;

    fetch("/change_memory_strategy", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ strategy })
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                showNotification(`Memory strategy changed to ${data.strategy}`, 'success');
            } else {
                showNotification(data.message, 'error');
            }
        })
        .catch(err => {
            console.error(err);
            showNotification('Failed to change memory strategy', 'error');
        });
}

// Memory blocks visualization
function updateMemoryBlocks(blocks) {
    const memoryBlocks = document.getElementById("memoryBlocks");
    memoryBlocks.innerHTML = "";

    blocks.forEach(block => {
        const blockElement = document.createElement("div");
        blockElement.className = `memory-block ${block.type.toLowerCase()}`;

        // Calculate width percentage
        const widthPercent = (block.size / 1024) * 100; // Assuming 1024MB total
        blockElement.style.width = `${Math.max(widthPercent, 2)}%`;

        // Create content
        let content = '';
        let tooltip = '';

        if (block.type === "OS") {
            content = 'OS';
            tooltip = `OS Block: ${block.size}MB`;
        } else if (block.type === "Process") {
            content = block.process_id;
            tooltip = `${block.process_id}: ${block.size}MB`;
            if (block.internal_fragmentation > 0) {
                content += `<div class="fragmentation">+${block.internal_fragmentation}MB</div>`;
            }
        } else {
            content = 'FREE';
            tooltip = `Free Block: ${block.size}MB`;
        }

        blockElement.innerHTML = content;
        blockElement.setAttribute('data-tooltip', tooltip);

        // Add deallocate button for process blocks
        if (block.type === "Process") {
            const deallocateBtn = document.createElement("button");
            deallocateBtn.className = "deallocate-btn";
            deallocateBtn.innerHTML = "<i class='fas fa-times'></i>";
            deallocateBtn.onclick = () => deallocateMemory(block.process_id);
            deallocateBtn.style.cssText = `
                position: absolute;
                top: 2px;
                right: 2px;
                background: rgba(255, 255, 255, 0.9);
                border: none;
                border-radius: 50%;
                width: 20px;
                height: 20px;
                cursor: pointer;
                font-size: 10px;
                color: #e53e3e;
                display: flex;
                align-items: center;
                justify-content: center;
            `;
            blockElement.appendChild(deallocateBtn);
        }

        memoryBlocks.appendChild(blockElement);
    });
}

// Process management functions
function showAddProcessModal() {
    document.getElementById('addProcessModal').classList.add('show');
}

function hideAddProcessModal() {
    document.getElementById('addProcessModal').classList.remove('show');
    document.getElementById('processName').value = '';
    document.getElementById('burstTime').value = '10';
}

function addProcess() {
    const name = document.getElementById("processName").value || "new_process";
    const priority = parseInt(document.getElementById("processPriority").value);
    const burstTime = parseInt(document.getElementById("burstTime").value);

    fetch("/add_process", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ name, priority, burst_time: burstTime })
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                hideAddProcessModal();
                showNotification('Process added successfully', 'success');
            }
        })
        .catch(err => {
            console.error(err);
            showNotification('Failed to add process', 'error');
        });
}

function killProcess(pid) {
    if (confirm('Are you sure you want to kill this process?')) {
        fetch(`/kill_process/${pid}`, {
            method: "DELETE"
        })
            .then(res => res.json())
            .then(data => {
                if (data.success) {
                    showNotification('Process killed successfully', 'success');
                }
            })
            .catch(err => {
                console.error(err);
                showNotification('Failed to kill process', 'error');
            });
    }
}

function changePriority(pid) {
    const newPriority = prompt("Enter new priority (1-5, where 1 is highest):", "3");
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
                    showNotification('Priority changed successfully', 'success');
                }
            })
            .catch(err => {
                console.error(err);
                showNotification('Failed to change priority', 'error');
            });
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
                showNotification('Scheduler changed successfully', 'success');
            }
        })
        .catch(err => {
            console.error(err);
            showNotification('Failed to change scheduler', 'error');
        });
}

function toggleGanttView() {
    const ganttChart = document.getElementById('ganttChart');
    ganttChart.classList.toggle('expanded');
}

// Gantt chart update
function updateGanttChart(ganttData) {
    const processAxis = document.querySelector(".process-axis");
    if (!processAxis) return;

    processAxis.innerHTML = "";

    const colors = [
        "#667eea", "#f093fb", "#4facfe", "#43e97b", "#fa709a", "#feca57", "#48dbfb", "#ff9ff3"
    ];

    ganttData.forEach((entry, index) => {
        const bar = document.createElement("div");
        bar.className = "gantt-bar";
        bar.style.background = colors[entry.pid % colors.length];
        bar.style.width = `${Math.max((entry.end_time - entry.start_time) * 15, 30)}px`;
        bar.textContent = entry.name.substring(0, 6).toUpperCase();
        bar.setAttribute("data-time", `${entry.start_time}-${entry.end_time}ms`);
        bar.title = `${entry.name} (${entry.start_time}-${entry.end_time}ms)`;

        processAxis.appendChild(bar);
    });
}

// Toast notification system
let toastId = 0;

function showToast(title, message, level = 'normal', duration = 5000) {
    const toastContainer = document.getElementById('toastContainer');
    const toastId = `toast-${Date.now()}`;

    const icons = {
        normal: '',
        warning: '',
        critical: ''
    };

    const toast = document.createElement('div');
    toast.className = `toast ${level}`;
    toast.id = toastId;

    toast.innerHTML = `
        <div class="toast-icon">${icons[level]}</div>
        <div class="toast-content">
            <div class="toast-title">${title}</div>
            <div class="toast-message">${message}</div>
        </div>
        <button class="toast-close" onclick="removeToast('${toastId}')">&times;</button>
    `;

    toastContainer.appendChild(toast);

    // Auto-remove after duration
    setTimeout(() => removeToast(toastId), duration);

    // Play sound for warnings and critical alerts
    if (level === 'warning') {
        playSound('warningSound');
    } else if (level === 'critical') {
        playSound('criticalSound');
    }

    // Add log entry
    addLogEntry(title, message, level);
}

function removeToast(toastId) {
    const toast = document.getElementById(toastId);
    if (toast) {
        toast.classList.add('removing');
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 300);
    }
}

function playSound(soundId) {
    const audio = document.getElementById(soundId);
    if (audio) {
        audio.currentTime = 0;
        audio.play().catch(e => console.log('Audio play failed:', e));
    }
}

// Log entry system
const logEntries = [];

function addLogEntry(title, message, level) {
    const timestamp = new Date().toLocaleString();
    logEntries.unshift({
        timestamp,
        title,
        message,
        level
    });

    // Keep only last 100 entries
    if (logEntries.length > 100) {
        logEntries.pop();
    }

    // Update log display if visible
    updateLogDisplay();
}

function updateLogDisplay() {
    const logContainer = document.getElementById('logEntries');
    if (logContainer) {
        logContainer.innerHTML = logEntries.slice(0, 20).map(entry => `
            <div class="log-entry ${entry.level}">
                <span class="log-time">${entry.timestamp}</span>
                <span class="log-title">${entry.title}</span>
                <span class="log-message">${entry.message}</span>
            </div>
        `).join('');
    }
}

function getLogEntries() {
    return logEntries;
}

// Enhanced notification system
function showNotification(message, type = 'info') {
    let level = 'normal';
    let title = 'System Update';

    if (type === 'warning') {
        level = 'warning';
        title = 'Warning';
    } else if (type === 'error') {
        level = 'critical';
        title = 'Critical Alert';
    } else if (type === 'success') {
        title = 'Success';
    }

    showToast(title, message, level);
}

// Historical Analytics System
const analyticsData = {
    cpuHistory: [],
    memoryHistory: [],
    alerts: { normal: 0, warning: 0, critical: 0 },
    peakMemory: 0,
    dailyCpuSum: 0,
    dailyCpuCount: 0,
    processUsage: {},
    startTime: Date.now()
};

function updateAnalytics(data) {
    const timestamp = Date.now();

    // Update history
    analyticsData.cpuHistory.push({ time: timestamp, value: data.cpu });
    analyticsData.memoryHistory.push({ time: timestamp, value: data.memory });

    // Keep only last 1000 data points
    if (analyticsData.cpuHistory.length > 1000) {
        analyticsData.cpuHistory.shift();
        analyticsData.memoryHistory.shift();
    }

    // Update peak memory
    if (data.memory > analyticsData.peakMemory) {
        analyticsData.peakMemory = data.memory;
        showToast('New Peak Memory', `Memory usage reached ${data.memory.toFixed(1)}%`, 'warning', 3000);
    }

    // Update daily CPU average
    analyticsData.dailyCpuSum += data.cpu;
    analyticsData.dailyCpuCount++;

    // Update alert counts
    if (data.alert_level) {
        analyticsData.alerts[data.alert_level]++;
    }

    // Update process usage (simulate for demo)
    if (!analyticsData.processUsage['chrome']) {
        analyticsData.processUsage['chrome'] = { cpu: 0, memory: 0, count: 0 };
    }
    analyticsData.processUsage['chrome'].cpu += data.cpu;
    analyticsData.processUsage['chrome'].memory += data.memory;
    analyticsData.processUsage['chrome'].count++;

    // Update analytics display
    updateAnalyticsDisplay();
}

function updateAnalyticsDisplay() {
    // Daily CPU average
    const dailyCpuAvg = analyticsData.dailyCpuCount > 0
        ? (analyticsData.dailyCpuSum / analyticsData.dailyCpuCount).toFixed(1)
        : '--';
    document.getElementById('dailyCpuAvg').innerText = `${dailyCpuAvg}%`;

    // Peak memory usage
    document.getElementById('peakMemoryUsage').innerText = `${analyticsData.peakMemory.toFixed(1)} MB`;

    // Most resource-hungry process
    let hungriestProcess = '--';
    let maxUsage = 0;

    for (const [process, data] of Object.entries(analyticsData.processUsage)) {
        const avgUsage = (data.cpu + data.memory) / (2 * data.count);
        if (avgUsage > maxUsage) {
            maxUsage = avgUsage;
            hungriestProcess = `${process} (${avgUsage.toFixed(1)}%)`;
        }
    }
    document.getElementById('hungriestProcess').innerText = hungriestProcess;

    // Total alerts
    const totalAlerts = analyticsData.alerts.warning + analyticsData.alerts.critical;
    document.getElementById('totalAlerts').innerText = totalAlerts;

    // Update charts
    updateAnalyticsCharts();
}

function updateAnalyticsCharts() {
    // CPU & Memory Trends Chart
    const ctx = document.getElementById('analyticsChart');
    if (ctx && ctx.chart) {
        ctx.chart.data.datasets[0].data = analyticsData.cpuHistory.slice(-50).map(d => d.value);
        ctx.chart.data.datasets[1].data = analyticsData.memoryHistory.slice(-50).map(d => d.value);
        ctx.chart.update('none');
    } else if (ctx) {
        ctx.chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: Array(50).fill(''),
                datasets: [{
                    label: 'CPU %',
                    data: analyticsData.cpuHistory.slice(-50).map(d => d.value),
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    tension: 0.4
                }, {
                    label: 'Memory %',
                    data: analyticsData.memoryHistory.slice(-50).map(d => d.value),
                    borderColor: '#f093fb',
                    backgroundColor: 'rgba(240, 147, 251, 0.1)',
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100
                    }
                }
            }
        });
    }

    // Alert Distribution Chart
    const alertCtx = document.getElementById('alertChart');
    if (alertCtx && alertCtx.chart) {
        alertCtx.chart.data.datasets[0].data = [
            analyticsData.alerts.normal,
            analyticsData.alerts.warning,
            analyticsData.alerts.critical
        ];
        alertCtx.chart.update('none');
    } else if (alertCtx) {
        alertCtx.chart = new Chart(alertCtx, {
            type: 'doughnut',
            data: {
                labels: ['Normal', 'Warning', 'Critical'],
                datasets: [{
                    data: [
                        analyticsData.alerts.normal,
                        analyticsData.alerts.warning,
                        analyticsData.alerts.critical
                    ],
                    backgroundColor: ['#22c55e', '#f59e0b', '#ef4444']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }
}

function exportAnalytics() {
    const data = {
        summary: {
            dailyCpuAverage: analyticsData.dailyCpuCount > 0
                ? (analyticsData.dailyCpuSum / analyticsData.dailyCpuCount).toFixed(1)
                : 0,
            peakMemory: analyticsData.peakMemory,
            totalAlerts: analyticsData.alerts.warning + analyticsData.alerts.critical,
            uptime: Date.now() - analyticsData.startTime
        },
        alerts: analyticsData.alerts,
        processUsage: analyticsData.processUsage,
        logEntries: getLogEntries()
    };

    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `analytics-${new Date().toISOString().split('T')[0]}.json`;
    a.click();
    URL.revokeObjectURL(url);

    showToast('Export Complete', 'Analytics data exported successfully', 'success');
}

function clearLog() {
    if (confirm('Are you sure you want to clear the activity log?')) {
        logEntries.length = 0;
        updateLogDisplay();
        showToast('Log Cleared', 'Activity log has been cleared', 'success');
    }
}


// Process Monitoring System
let currentProcesses = [];
let filteredProcesses = [];

function updateProcessList(processes) {
    const processList = document.getElementById('processList');
    if (!processList || !processes) return;

    processList.innerHTML = '';

    // Show first 10 processes
    const displayProcesses = processes.slice(0, 10);

    displayProcesses.forEach(process => {
        const div = document.createElement('div');
        div.style.cssText = 'padding: 10px; margin: 5px 0; border: 1px solid #ccc; border-radius: 5px; background: #f9f9f9;';

        if (process.type === 'browser') {
            div.innerHTML = `
                <div style="display: flex; justify-content: space-between;">
                    <span><strong>${process.name}</strong> (${process.processes.length} processes)</span>
                    <span>CPU: ${process.total_cpu.toFixed(1)}% | MEM: ${process.total_memory.toFixed(1)}MB</span>
                </div>
            `;
        } else {
            div.innerHTML = `
                <div style="display: flex; justify-content: space-between;">
                    <span><strong>${process.name}</strong> (PID: ${process.pid})</span>
                    <span>CPU: ${process.cpu.toFixed(1)}% | MEM: ${process.memory_mb.toFixed(1)}MB</span>
                </div>
            `;
        }

        processList.appendChild(div);
    });

    if (processes.length > 10) {
        const moreDiv = document.createElement('div');
        moreDiv.style.cssText = 'text-align: center; padding: 10px; color: #666;';
        moreDiv.textContent = `... and ${processes.length - 10} more processes`;
        processList.appendChild(moreDiv);
    }
}

function createProcessItem(process) {
    const div = document.createElement('div');

    console.log('Creating item for process:', process.name, 'type:', process.type);

    // Simple debug version first
    div.className = 'process-item';
    div.style.padding = '10px';
    div.style.border = '1px solid #ccc';
    div.style.margin = '5px 0';
    div.style.borderRadius = '5px';
    div.style.backgroundColor = '#f9f9f9';

    if (process.type === 'browser') {
        div.innerHTML = `
            <div style="display: flex; align-items: center; gap: 10px;">
                <span style="font-size: 20px;">${process.icon || '🌐'}</span>
                <div style="flex: 1;">
                    <div style="font-weight: bold;">${process.name}</div>
                    <div style="font-size: 12px; color: #666;">${process.processes.length} processes</div>
                </div>
                <div style="text-align: right;">
                    <div>CPU: ${process.total_cpu.toFixed(1)}%</div>
                    <div>MEM: ${process.total_memory.toFixed(1)}MB</div>
                </div>
            </div>
        `;
    } else {
        div.innerHTML = `
            <div style="display: flex; align-items: center; gap: 10px;">
                <span style="font-size: 20px;">⚙️</span>
                <div style="flex: 1;">
                    <div style="font-weight: bold;">${process.name}</div>
                    <div style="font-size: 12px; color: #666;">PID: ${process.pid}</div>
                </div>
                <div style="text-align: right;">
                    <div>CPU: ${process.cpu.toFixed(1)}%</div>
                    <div>MEM: ${process.memory_mb.toFixed(1)}MB</div>
                </div>
            </div>
        `;
    }

    return div;
}

function filterProcesses() {
    const searchTerm = document.getElementById('processSearch').value.toLowerCase();
    const sortBy = document.getElementById('processSort').value;

    // Filter
    filteredProcesses = currentProcesses.filter(process => {
        const name = process.name.toLowerCase();
        const pid = process.pid ? process.pid.toString() : '';

        return name.includes(searchTerm) || pid.includes(searchTerm);
    });

    // Sort
    filteredProcesses.sort((a, b) => {
        let aValue, bValue;

        switch (sortBy) {
            case 'cpu':
                aValue = a.total_cpu || a.cpu;
                bValue = b.total_cpu || b.cpu;
                break;
            case 'memory':
                aValue = a.total_memory || a.memory_mb;
                bValue = b.total_memory || b.memory_mb;
                break;
            case 'name':
                aValue = a.name.toLowerCase();
                bValue = b.name.toLowerCase();
                break;
            default:
                return 0;
        }

        if (sortBy === 'name') {
            return aValue.localeCompare(bValue);
        } else {
            return bValue - aValue; // Descending for CPU/Memory
        }
    });

    updateProcessList(filteredProcesses);
}

function refreshProcesses() {
    showToast('Refreshing', 'Updating process list...', 'normal');
    fetchData(); // This will update the process list
}

// Event listeners for process controls
document.addEventListener('DOMContentLoaded', function () {
    const processSearch = document.getElementById('processSearch');
    const processSort = document.getElementById('processSort');

    if (processSearch) {
        processSearch.addEventListener('input', filterProcesses);
    }

    if (processSort) {
        processSort.addEventListener('change', filterProcesses);
    }
});

// AI Insights System
function updateAIInsights(aiData) {
    // Update health score
    const healthScore = aiData.health_score || 0;
    const healthScoreElement = document.getElementById('healthScoreValue');
    healthScoreElement.innerText = healthScore;

    // Update health score color
    const healthCard = healthScoreElement.closest('.health-score');
    if (healthScore >= 80) {
        healthCard.style.background = 'linear-gradient(135deg, #10b981, #059669)';
    } else if (healthScore >= 60) {
        healthCard.style.background = 'linear-gradient(135deg, #f59e0b, #d97706)';
    } else {
        healthCard.style.background = 'linear-gradient(135deg, #ef4444, #dc2626)';
    }

    // Update CPU prediction
    const cpuPrediction = aiData.cpu_prediction;
    const predictionStatus = document.getElementById('cpuPredictionStatus');
    const predictionValue = document.getElementById('cpuPredictionValue');

    if (cpuPrediction.status) {
        predictionStatus.innerText = cpuPrediction.status.toUpperCase();
        predictionStatus.className = `prediction-status ${cpuPrediction.status}`;
        predictionValue.innerText = `${cpuPrediction.predicted_value.toFixed(1)}%`;

        // Trigger alert for critical predictions
        if (cpuPrediction.status === 'critical') {
            showToast('CPU Overload Predicted', `CPU predicted to reach ${cpuPrediction.predicted_value.toFixed(1)}% in 5 minutes`, 'critical', 8000);
        } else if (cpuPrediction.status === 'warning') {
            showToast('CPU Warning', `CPU predicted to reach ${cpuPrediction.predicted_value.toFixed(1)}% in 5 minutes`, 'warning', 6000);
        }
    } else {
        predictionStatus.innerText = 'STABLE';
        predictionStatus.className = 'prediction-status';
        predictionValue.innerText = `${cpuPrediction.predicted_value.toFixed(1)}%`;
    }

    // Update anomalies
    const anomalyList = document.getElementById('anomalyList');
    anomalyList.innerHTML = '';

    if (aiData.anomalies && aiData.anomalies.length > 0) {
        aiData.anomalies.forEach(anomaly => {
            const anomalyItem = document.createElement('div');
            anomalyItem.className = `anomaly-item ${anomaly.severity}`;
            anomalyItem.innerText = anomaly.message;
            anomalyList.appendChild(anomalyItem);

            // Log anomaly
            addLogEntry('Anomaly Detected', anomaly.message, anomaly.severity === 'high' ? 'critical' : 'warning');
        });
    } else {
        anomalyList.innerHTML = '<div class="anomaly-item">No anomalies detected</div>';
    }

    // Update suggestions
    const suggestionsList = document.getElementById('aiSuggestions');
    suggestionsList.innerHTML = '';

    if (aiData.suggestions && aiData.suggestions.length > 0) {
        aiData.suggestions.forEach(suggestion => {
            const suggestionItem = document.createElement('div');
            suggestionItem.className = `suggestion-item ${suggestion.priority}`;

            const icon = suggestion.priority === 'high' ? '!' :
                suggestion.priority === 'medium' ? 'i' : '✓';

            suggestionItem.innerHTML = `
                <div class="suggestion-icon">${icon}</div>
                <div class="suggestion-content">
                    <div class="suggestion-message">${suggestion.message}</div>
                    <div class="suggestion-reason">${suggestion.reason}</div>
                </div>
            `;

            // Add click handler for actionable suggestions
            if (suggestion.action === 'terminate_process') {
                suggestionItem.style.cursor = 'pointer';
                suggestionItem.onclick = () => {
                    if (confirm(`Execute suggestion: ${suggestion.message}?`)) {
                        showToast('Action Executed', 'Process termination simulated', 'success');
                        addLogEntry('AI Action', suggestion.message, 'normal');
                    }
                };
            }

            suggestionsList.appendChild(suggestionItem);
        });
    } else {
        suggestionsList.innerHTML = '<div class="suggestion-item">No suggestions at this time</div>';
    }

    // Update insights
    const insightsList = document.getElementById('aiInsights');
    insightsList.innerHTML = '';

    if (aiData.insights && aiData.insights.length > 0) {
        aiData.insights.forEach(insight => {
            const insightItem = document.createElement('div');
            insightItem.className = 'insight-item';
            insightItem.innerText = insight;
            insightsList.appendChild(insightItem);
        });
    } else {
        insightsList.innerHTML = '<div class="insight-item">Collecting data for insights...</div>';
    }
}

// Notification system
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;

    // Style the notification
    Object.assign(notification.style, {
        position: 'fixed',
        top: '20px',
        right: '20px',
        padding: '12px 20px',
        borderRadius: '8px',
        color: 'white',
        fontWeight: '500',
        zIndex: '3000',
        opacity: '0',
        transform: 'translateX(100%)',
        transition: 'all 0.3s ease'
    });

    // Set background color based on type
    switch (type) {
        case 'success':
            notification.style.background = 'linear-gradient(135deg, #48bb78, #38a169)';
            break;
        case 'error':
            notification.style.background = 'linear-gradient(135deg, #f56565, #e53e3e)';
            break;
        default:
            notification.style.background = 'linear-gradient(135deg, #667eea, #764ba2)';
    }

    document.body.appendChild(notification);

    // Animate in
    setTimeout(() => {
        notification.style.opacity = '1';
        notification.style.transform = 'translateX(0)';
    }, 100);

    // Remove after 3 seconds
    setTimeout(() => {
        notification.style.opacity = '0';
        notification.style.transform = 'translateX(100%)';
        setTimeout(() => {
            document.body.removeChild(notification);
        }, 300);
    }, 3000);
}

// Sidebar navigation
document.addEventListener('DOMContentLoaded', function () {
    const navLinks = document.querySelectorAll('.sidebar-nav a');
    navLinks.forEach(link => {
        link.addEventListener('click', function (e) {
            e.preventDefault();
            navLinks.forEach(l => l.classList.remove('active'));
            this.classList.add('active');
        });
    });

    // Close modal when clicking outside
    document.getElementById('addProcessModal').addEventListener('click', function (e) {
        if (e.target === this) {
            hideAddProcessModal();
        }
    });

    document.getElementById('allocateModal').addEventListener('click', function (e) {
        if (e.target === this) {
            hideAllocateModal();
        }
    });

    document.getElementById('resourceModal').addEventListener('click', function (e) {
        if (e.target === this) {
            hideResourceModal();
        }
    });

    // Memory strategy change listener
    document.getElementById('allocationStrategy').addEventListener('change', changeMemoryStrategy);

    // Start data fetching
    setInterval(fetchData, 2000);
    fetchData();
});

// Keyboard shortcuts
document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
        hideAddProcessModal();
    }
    if (e.ctrlKey && e.key === 'n') {
        e.preventDefault();
        showAddProcessModal();
    }
});
