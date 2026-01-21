import psutil
import statistics
import random
import time
from enum import Enum
from collections import deque

PROCESS_NAME = "chrome"

# ---- DEMO-FRIENDLY TUNING ----
ANOMALY_THRESHOLD = 1.2      # more sensitive for Chrome video detection
BASELINE_SAMPLES = 5         # faster baseline learning
CONSECUTIVE_LIMIT = 1        # trigger anomaly immediately

# ---- ALERT THRESHOLDS ----
CPU_WARNING_THRESHOLD = 75   # %
CPU_CRITICAL_THRESHOLD = 90   # %
MEMORY_WARNING_THRESHOLD = 80 # %
MEMORY_CRITICAL_THRESHOLD = 95 # %

# ---- SCHEDULING CONFIG ----
SCHEDULING_ALGORITHM = "Round Robin"  # FCFS, Round Robin, Priority
TIME_QUANTUM = 4  # ms for Round Robin

# ---- MEMORY MANAGEMENT CONFIG ----
MEMORY_SIZE = 1024  # MB
BLOCK_SIZE = 64     # MB
ALLOCATION_STRATEGY = "First Fit"  # First Fit, Best Fit, Worst Fit

class AllocationStrategy(Enum):
    FIRST_FIT = "First Fit"
    BEST_FIT = "Best Fit"
    WORST_FIT = "Worst Fit"

class MemoryBlock:
    def __init__(self, start, size, process_id=None, block_type="Free"):
        self.start = start
        self.size = size
        self.process_id = process_id
        self.block_type = block_type  # "OS", "Process", "Free"
        self.internal_fragmentation = 0
        
class MemoryManager:
    def __init__(self, total_size, allocation_strategy="First Fit"):
        self.total_size = total_size
        self.allocation_strategy = allocation_strategy
        self.blocks = []
        self.process_counter = 0
        self.external_fragmentation = 0
        
        # Initialize with OS block and free space
        self.blocks.append(MemoryBlock(0, 128, None, "OS"))  # OS reserves 128MB
        self.blocks.append(MemoryBlock(128, total_size - 128, None, "Free"))
        
    def allocate_memory(self, process_name, requested_size):
        self.process_counter += 1
        process_id = f"P{self.process_counter}"
        
        # Find suitable block based on strategy
        suitable_block = None
        
        if self.allocation_strategy == AllocationStrategy.FIRST_FIT.value:
            suitable_block = self._first_fit(requested_size)
        elif self.allocation_strategy == AllocationStrategy.BEST_FIT.value:
            suitable_block = self._best_fit(requested_size)
        elif self.allocation_strategy == AllocationStrategy.WORST_FIT.value:
            suitable_block = self._worst_fit(requested_size)
            
        if suitable_block:
            return self._allocate_to_block(suitable_block, process_id, process_name, requested_size)
        else:
            return None
            
    def _first_fit(self, size):
        for block in self.blocks:
            if block.block_type == "Free" and block.size >= size:
                return block
        return None
        
    def _best_fit(self, size):
        best_block = None
        min_waste = float('inf')
        
        for block in self.blocks:
            if block.block_type == "Free" and block.size >= size:
                waste = block.size - size
                if waste < min_waste:
                    min_waste = waste
                    best_block = block
                    
        return best_block
        
    def _worst_fit(self, size):
        worst_block = None
        max_waste = -1
        
        for block in self.blocks:
            if block.block_type == "Free" and block.size >= size:
                waste = block.size - size
                if waste > max_waste:
                    max_waste = waste
                    worst_block = block
                    
        return worst_block
        
    def _allocate_to_block(self, block, process_id, process_name, size):
        block_index = self.blocks.index(block)
        
        # Calculate internal fragmentation
        internal_frag = block.size - size
        
        # Replace the free block with allocated block
        allocated_block = MemoryBlock(block.start, size, process_id, "Process")
        allocated_block.internal_fragmentation = internal_frag
        self.blocks[block_index] = allocated_block
        
        # If there's remaining space, create a new free block
        if internal_frag > 0:
            remaining_block = MemoryBlock(
                block.start + size, 
                internal_frag, 
                None, 
                "Free"
            )
            self.blocks.insert(block_index + 1, remaining_block)
            
        # Calculate external fragmentation
        self._calculate_external_fragmentation()
        
        return {
            "process_id": process_id,
            "process_name": process_name,
            "allocated_size": size,
            "block_start": block.start,
            "internal_fragmentation": internal_frag
        }
        
    def deallocate_memory(self, process_id):
        for block in self.blocks:
            if block.process_id == process_id:
                block.block_type = "Free"
                block.process_id = None
                block.internal_fragmentation = 0
                
        # Merge adjacent free blocks
        self._merge_free_blocks()
        self._calculate_external_fragmentation()
        return True
        
    def _merge_free_blocks(self):
        merged = True
        while merged:
            merged = False
            i = 0
            while i < len(self.blocks) - 1:
                current = self.blocks[i]
                next_block = self.blocks[i + 1]
                
                if current.block_type == "Free" and next_block.block_type == "Free":
                    # Merge blocks
                    merged_block = MemoryBlock(
                        current.start,
                        current.size + next_block.size,
                        None,
                        "Free"
                    )
                    self.blocks[i] = merged_block
                    del self.blocks[i + 1]
                    merged = True
                else:
                    i += 1
                    
    def _calculate_external_fragmentation(self):
        total_free = 0
        max_free = 0
        
        for block in self.blocks:
            if block.block_type == "Free":
                total_free += block.size
                if block.size > max_free:
                    max_free = block.size
                    
        # External fragmentation is the sum of free blocks that are too small
        # for typical process requests (assuming average request of 64MB)
        average_request = 64
        self.external_fragmentation = sum(
            block.size for block in self.blocks 
            if block.block_type == "Free" and block.size < average_request
        )
        
    def get_memory_state(self):
        total_internal_frag = sum(
            block.internal_fragmentation for block in self.blocks 
            if block.block_type == "Process"
        )
        
        used_memory = sum(
            block.size for block in self.blocks 
            if block.block_type == "Process"
        )
        
        return {
            "strategy": self.allocation_strategy,
            "total_size": self.total_size,
            "used_memory": used_memory,
            "free_memory": self.total_size - used_memory,
            "internal_fragmentation": total_internal_frag,
            "external_fragmentation": self.external_fragmentation,
            "blocks": [
                {
                    "start": block.start,
                    "size": block.size,
                    "process_id": block.process_id,
                    "type": block.block_type,
                    "internal_fragmentation": block.internal_fragmentation
                }
                for block in self.blocks
            ]
        }
        
    def change_strategy(self, new_strategy):
        self.allocation_strategy = new_strategy
        # Note: In a real system, changing strategy might require
        # reallocation of existing blocks
        
# ---- DEADLOCK DETECTION CONFIG ----
RESOURCES = {
    "R1": {"total": 10, "name": "Printer"},
    "R2": {"total": 5, "name": "Scanner"},
    "R3": {"total": 7, "name": "Modem"},
    "R4": {"total": 8, "name": "CD Drive"}
}

class DeadlockDetector:
    def __init__(self):
        self.processes = {}
        self.available = {res: data["total"] for res, data in RESOURCES.items()}
        self.maximum = {}
        self.allocation = {}
        self.need = {}
        self.deadlock_detected = False
        self.safe_state = True
        
    def add_process(self, process_id, max_resources):
        # Ensure all resources are included in max_resources
        full_max_resources = {res: max_resources.get(res, 0) for res in RESOURCES.keys()}
        
        self.processes[process_id] = {
            "max": full_max_resources.copy(),
            "allocation": {res: 0 for res in RESOURCES.keys()}
        }
        self.maximum[process_id] = full_max_resources.copy()
        self.allocation[process_id] = {res: 0 for res in RESOURCES.keys()}
        self.need[process_id] = full_max_resources.copy()
        
    def request_resources(self, process_id, request):
        if process_id not in self.processes:
            return False, "Process not found"
            
        # Check if request is less than or equal to need
        for res in RESOURCES.keys():
            request_count = request.get(res, 0)
            if request_count > self.need[process_id][res]:
                return False, "Request exceeds maximum claim"
                
        # Check if request is less than or equal to available
        for res in RESOURCES.keys():
            request_count = request.get(res, 0)
            if request_count > self.available[res]:
                return False, "Insufficient resources available"
                
        # Pretend to allocate
        temp_available = self.available.copy()
        temp_allocation = {p: self.allocation[p].copy() for p in self.allocation}
        temp_need = {p: self.need[p].copy() for p in self.need}
        
        # Allocate resources
        for res in RESOURCES.keys():
            request_count = request.get(res, 0)
            temp_available[res] -= request_count
            temp_allocation[process_id][res] += request_count
            temp_need[process_id][res] -= request_count
            
        # Check if system is in safe state
        if self._is_safe_state(temp_allocation, temp_need, temp_available):
            # Actually allocate
            self.available = temp_available
            self.allocation = temp_allocation
            self.need = temp_need
            self.safe_state = True
            self.deadlock_detected = False
            return True, "Resource allocated successfully"
        else:
            self.safe_state = False
            return False, "System would be in unsafe state"
            
    def release_resources(self, process_id, release):
        if process_id not in self.processes:
            return False, "Process not found"
            
        # Check if release is valid
        for res in RESOURCES.keys():
            release_count = release.get(res, 0)
            if release_count > self.allocation[process_id][res]:
                return False, "Cannot release more than allocated"
                
        # Release resources
        for res in RESOURCES.keys():
            release_count = release.get(res, 0)
            self.available[res] += release_count
            self.allocation[process_id][res] -= release_count
            self.need[process_id][res] += release_count
            
        # Check for deadlock
        self._check_deadlock()
        return True, "Resources released successfully"
        
    def _is_safe_state(self, allocation, need, available):
        work = available.copy()
        finish = {p: False for p in self.processes}
        
        # Find a process that can finish
        while True:
            found = False
            for process_id in self.processes:
                if not finish[process_id]:
                    can_finish = True
                    for res in RESOURCES.keys():
                        if need[process_id].get(res, 0) > work[res]:
                            can_finish = False
                            break
                    if can_finish:
                        # Process can finish
                        for res in RESOURCES.keys():
                            work[res] += allocation[process_id].get(res, 0)
                        finish[process_id] = True
                        found = True
                        break
            if not found:
                break
                
        # If all processes can finish, system is safe
        return all(finish.values())
        
    def _check_deadlock(self):
        # Simple deadlock detection: check for circular wait
        unfinished = [p for p in self.processes if any(self.need[p].get(res, 0) > 0 for res in RESOURCES.keys())]
        
        if len(unfinished) == 0:
            self.deadlock_detected = False
            return
            
        # Check if any unfinished process can get resources
        can_proceed = False
        for process_id in unfinished:
            can_get_all = True
            for res in RESOURCES.keys():
                if self.need[process_id].get(res, 0) > self.available[res]:
                    can_get_all = False
                    break
            if can_get_all:
                can_proceed = True
                break
                
        self.deadlock_detected = not can_proceed and len(unfinished) > 0
        
    def get_resource_allocation_graph(self):
        nodes = []
        edges = []
        
        # Add resource nodes
        for res_id, res_data in RESOURCES.items():
            allocated_count = sum(self.allocation[p].get(res_id, 0) for p in self.processes)
            available_count = self.available[res_id]
            nodes.append({
                "id": res_id,
                "label": f"{res_data['name']}\n({allocated_count}/{res_data['total']})",
                "type": "resource",
                "available": available_count
            })
            
        # Add process nodes
        for process_id in self.processes:
            total_need = sum(self.need[process_id].values())
            total_allocated = sum(self.allocation[process_id].values())
            nodes.append({
                "id": process_id,
                "label": f"{process_id}\n({total_allocated}/{total_need})",
                "type": "process"
            })
            
        # Add allocation edges (process -> resource)
        for process_id in self.processes:
            for res_id in RESOURCES.keys():
                if self.allocation[process_id].get(res_id, 0) > 0:
                    edges.append({
                        "from": process_id,
                        "to": res_id,
                        "type": "allocation",
                        "count": self.allocation[process_id].get(res_id, 0)
                    })

        # Add request edges (process -> resource) for pending requests
        for process_id in self.processes:
            for res_id in RESOURCES.keys():
                if self.need[process_id].get(res_id, 0) > 0:
                    edges.append({
                        "from": process_id,
                        "to": res_id,
                        "type": "request",
                        "count": self.need[process_id].get(res_id, 0)
                    })

        return {
            "nodes": nodes,
            "edges": edges
        }

    def get_system_state(self):
        self._check_deadlock()
        return {
            "safe_state": self.safe_state,
            "deadlock_detected": self.deadlock_detected,
            "available_resources": self.available,
            "processes": {
                pid: {
                    "allocation": {res: self.allocation[pid].get(res, 0) for res in RESOURCES.keys()},
                    "need": {res: self.need[pid].get(res, 0) for res in RESOURCES.keys()},
                    "maximum": {res: self.maximum[pid].get(res, 0) for res in RESOURCES.keys()}
                }
                for pid in self.processes
            },
            "resource_allocation_graph": self.get_resource_allocation_graph()
        }
        
# Global deadlock detector instance
deadlock_detector = DeadlockDetector()

# Global memory manager instance
memory_manager = MemoryManager(MEMORY_SIZE, ALLOCATION_STRATEGY)

# ---- AI RULE-BASED ENGINE ----
class AIAnalyzer:
    def __init__(self):
        self.cpu_history = []
        self.memory_history = []
        self.process_patterns = {}
        self.predictions = []
        self.insights = []
        
    def analyze_trend(self, history):
        """Analyze trend direction and velocity"""
        if len(history) < 3:
            return "stable", 0
            
        recent = history[-5:] if len(history) >= 5 else history
        if len(recent) < 2:
            return "stable", 0
            
        # Calculate trend
        changes = []
        for i in range(1, len(recent)):
            change = recent[i] - recent[i-1]
            changes.append(change)
            
        avg_change = sum(changes) / len(changes) if changes else 0
        
        # Determine trend direction
        if avg_change > 2:
            return "increasing", avg_change
        elif avg_change < -2:
            return "decreasing", avg_change
        else:
            return "stable", avg_change
    
    def predict_cpu_overload(self, current_cpu):
        """Predict CPU overload in next 5 minutes"""
        if len(self.cpu_history) < 5:
            return None, 0
            
        trend, velocity = self.analyze_trend(self.cpu_history)
        
        # Simple linear prediction
        predicted_cpu = current_cpu + (velocity * 5)
        
        if predicted_cpu > 90:
            return "critical", predicted_cpu
        elif predicted_cpu > 75:
            return "warning", predicted_cpu
        else:
            return None, predicted_cpu
    
    def detect_abnormal_behavior(self, current_cpu, current_memory):
        """Detect abnormal patterns"""
        anomalies = []
        
        # CPU anomalies
        if len(self.cpu_history) >= 10:
            avg_cpu = sum(self.cpu_history[-10:]) / 10
            if current_cpu > avg_cpu * 1.5:
                anomalies.append({
                    "type": "cpu_spike",
                    "severity": "high",
                    "message": f"CPU spike detected: {current_cpu:.1f}% vs average {avg_cpu:.1f}%"
                })
        
        # Memory anomalies
        if len(self.memory_history) >= 10:
            avg_mem = sum(self.memory_history[-10:]) / 10
            if current_memory > avg_mem * 1.3:
                anomalies.append({
                    "type": "memory_leak",
                    "severity": "medium",
                    "message": f"Potential memory leak: {current_memory:.1f}% vs average {avg_mem:.1f}%"
                })
        
        # Sudden changes
        if len(self.cpu_history) >= 2:
            cpu_change = abs(current_cpu - self.cpu_history[-1])
            if cpu_change > 20:
                anomalies.append({
                    "type": "sudden_change",
                    "severity": "medium",
                    "message": f"Sudden CPU change: {cpu_change:.1f}% in 2 seconds"
                })
        
        return anomalies
    
    def generate_action_suggestions(self, current_cpu, current_memory, processes):
        """Generate intelligent action suggestions"""
        suggestions = []
        
        # High CPU suggestions
        if current_cpu > 80:
            # Find highest CPU process (simulated)
            suggestions.append({
                "action": "terminate_process",
                "priority": "high",
                "message": f"Consider terminating high CPU process (PID: {random.randint(1000, 9999)})",
                "reason": f"CPU usage at {current_cpu:.1f}% exceeds safe threshold"
            })
        
        # High memory suggestions
        if current_memory > 85:
            suggestions.append({
                "action": "clear_memory",
                "priority": "medium",
                "message": "Clear memory cache and restart memory-intensive applications",
                "reason": f"Memory usage at {current_memory:.1f}% may cause system slowdown"
            })
        
        # Trend-based suggestions
        if len(self.cpu_history) >= 5:
            trend, velocity = self.analyze_trend(self.cpu_history)
            if trend == "increasing" and velocity > 3:
                suggestions.append({
                    "action": "monitor_closely",
                    "priority": "medium",
                    "message": "Monitor system closely - CPU trending upward rapidly",
                    "reason": f"CPU increasing at {velocity:.1f}% per interval"
                })
        
        # Process-specific suggestions
        if current_cpu > 70 and len(processes) > 5:
            suggestions.append({
                "action": "prioritize_processes",
                "priority": "low",
                "message": "Consider adjusting process priorities",
                "reason": "High system load with multiple active processes"
            })
        
        return suggestions
    
    def update_history(self, cpu, memory):
        """Update historical data"""
        self.cpu_history.append(cpu)
        self.memory_history.append(memory)
        
        # Keep only last 100 data points
        if len(self.cpu_history) > 100:
            self.cpu_history.pop(0)
            self.memory_history.pop(0)
    
    def get_ai_insights(self, current_cpu, current_memory, processes):
        """Get comprehensive AI insights"""
        # Update history
        self.update_history(current_cpu, current_memory)
        
        # Generate predictions
        cpu_prediction, predicted_value = self.predict_cpu_overload(current_cpu)
        
        # Detect anomalies
        anomalies = self.detect_abnormal_behavior(current_cpu, current_memory)
        
        # Generate suggestions
        suggestions = self.generate_action_suggestions(current_cpu, current_memory, processes)
        
        # Calculate system health score
        health_score = self.calculate_health_score(current_cpu, current_memory, anomalies)
        
        return {
            "cpu_prediction": {
                "status": cpu_prediction,
                "predicted_value": predicted_value,
                "timeframe": "5 minutes"
            },
            "anomalies": anomalies,
            "suggestions": suggestions,
            "health_score": health_score,
            "insights": self.generate_insights(current_cpu, current_memory)
        }
    
    def calculate_health_score(self, cpu, memory, anomalies):
        """Calculate overall system health score (0-100)"""
        base_score = 100
        
        # CPU impact
        if cpu > 90:
            base_score -= 30
        elif cpu > 75:
            base_score -= 15
        elif cpu > 50:
            base_score -= 5
        
        # Memory impact
        if memory > 95:
            base_score -= 25
        elif memory > 80:
            base_score -= 10
        elif memory > 60:
            base_score -= 3
        
        # Anomaly impact
        for anomaly in anomalies:
            if anomaly["severity"] == "high":
                base_score -= 10
            elif anomaly["severity"] == "medium":
                base_score -= 5
        
        return max(0, base_score)
    
    def generate_insights(self, cpu, memory):
        """Generate intelligent insights"""
        insights = []
        
        if len(self.cpu_history) >= 10:
            trend, velocity = self.analyze_trend(self.cpu_history)
            if trend == "increasing":
                insights.append(f"CPU trending upward at {velocity:.1f}% per interval")
            elif trend == "decreasing":
                insights.append(f"CPU trending downward at {abs(velocity):.1f}% per interval")
        
        if cpu > 80 and memory > 70:
            insights.append("Both CPU and memory under high load - consider system optimization")
        
        if len(self.cpu_history) >= 20:
            volatility = sum(abs(self.cpu_history[i] - self.cpu_history[i-1]) for i in range(1, min(20, len(self.cpu_history))))
            if volatility > 100:
                insights.append("High system volatility detected - unstable workload pattern")
        
        return insights

# Global AI analyzer instance
ai_analyzer = AIAnalyzer()

# Initialize with some demo processes
deadlock_detector.add_process("P1", {"R1": 3, "R2": 2, "R3": 2, "R4": 1})
deadlock_detector.add_process("P2", {"R1": 2, "R3": 3, "R4": 2})
deadlock_detector.add_process("P3", {"R2": 3, "R3": 1, "R4": 3})

# Simulate some initial allocations
deadlock_detector.request_resources("P1", {"R1": 2, "R2": 1, "R3": 1})
deadlock_detector.request_resources("P2", {"R1": 1, "R3": 2})
deadlock_detector.request_resources("P3", {"R2": 2})

class ProcessState(Enum):
    RUNNING = "Running"
    READY = "Ready"
    WAITING = "Waiting"
    TERMINATED = "Terminated"

class Process:
    def __init__(self, pid, name):
        self.pid = pid
        self.name = name
        self.state = ProcessState.READY
        self.priority = random.randint(1, 5)  # 1=highest, 5=lowest
        self.burst_time = random.randint(5, 20)  # simulated execution time
        self.wait_time = 0
        self.turnaround_time = 0
        self.remaining_time = self.burst_time
        self.arrival_time = time.time()
        self.start_time = None
        self.completion_time = None

class Scheduler:
    def __init__(self, algorithm="Round Robin", time_quantum=4):
        self.algorithm = algorithm
        self.time_quantum = time_quantum
        self.ready_queue = deque()
        self.waiting_queue = deque()
        self.running_process = None
        self.completed_processes = []
        self.context_switches = 0
        self.current_time = 0
        self.gantt_chart = []  # Store execution timeline
        self.process_counter = 1000  # For generating unique PIDs
    
    def add_process(self, process):
        self.ready_queue.append(process)
    
    def schedule_next(self):
        if self.running_process and self.running_process.state == ProcessState.RUNNING:
            if self.running_process.remaining_time <= 0:
                self.running_process.state = ProcessState.TERMINATED
                self.running_process.completion_time = time.time()
                self.completed_processes.append(self.running_process)
                self.running_process = None
            elif self.algorithm == "Round Robin":
                self.running_process.state = ProcessState.READY
                self.ready_queue.append(self.running_process)
                self.running_process = None
                self.context_switches += 1
        
        if not self.running_process and self.ready_queue:
            if self.algorithm == "FCFS":
                self.running_process = self.ready_queue.popleft()
            elif self.algorithm == "Round Robin":
                self.running_process = self.ready_queue.popleft()
            elif self.algorithm == "Priority":
                # Sort by priority (lower number = higher priority)
                self.ready_queue = deque(sorted(self.ready_queue, key=lambda p: p.priority))
                self.running_process = self.ready_queue.popleft()
            
            if self.running_process:
                self.running_process.state = ProcessState.RUNNING
                if self.running_process.start_time is None:
                    self.running_process.start_time = time.time()
                self.context_switches += 1
    
    def execute_time_slice(self):
        if self.running_process:
            execution_time = self.time_quantum if self.algorithm == "Round Robin" else 1
            actual_execution = min(execution_time, self.running_process.remaining_time)
            
            # Add to Gantt chart
            self.gantt_chart.append({
                'pid': self.running_process.pid,
                'name': self.running_process.name,
                'start_time': self.current_time,
                'end_time': self.current_time + actual_execution,
                'state': 'Running'
            })
            
            self.running_process.remaining_time -= actual_execution
            self.current_time += actual_execution
        
        # Update waiting times for processes in ready queue
        for process in self.ready_queue:
            process.wait_time += 1
            process.turnaround_time += 1
    
    def add_new_process(self, name, priority=None):
        self.process_counter += 1
        process = Process(self.process_counter, name)
        if priority:
            process.priority = priority
        process.arrival_time = self.current_time
        self.ready_queue.append(process)
        return process
    
    def kill_process(self, pid):
        # Remove from running
        if self.running_process and self.running_process.pid == pid:
            self.running_process.state = ProcessState.TERMINATED
            self.running_process.completion_time = self.current_time
            self.completed_processes.append(self.running_process)
            self.running_process = None
            return True
        
        # Remove from ready queue
        for i, process in enumerate(self.ready_queue):
            if process.pid == pid:
                process.state = ProcessState.TERMINATED
                process.completion_time = self.current_time
                self.completed_processes.append(process)
                del self.ready_queue[i]
                return True
        
        return False
    
    def change_priority(self, pid, new_priority):
        for process in self.ready_queue:
            if process.pid == pid:
                process.priority = new_priority
                return True
        return False
    
    def get_system_state(self):
        processes_info = []
        
        if self.running_process:
            # Calculate metrics
            turnaround = self.current_time - self.running_process.arrival_time
            processes_info.append({
                'pid': self.running_process.pid,
                'name': self.running_process.name,
                'state': self.running_process.state.value,
                'priority': self.running_process.priority,
                'remaining_time': max(0, self.running_process.remaining_time),
                'wait_time': self.running_process.wait_time,
                'turnaround_time': turnaround
            })
        
        for process in list(self.ready_queue)[:5]:  # Show max 5 processes
            turnaround = self.current_time - process.arrival_time + process.remaining_time
            processes_info.append({
                'pid': process.pid,
                'name': process.name,
                'state': process.state.value,
                'priority': process.priority,
                'remaining_time': process.remaining_time,
                'wait_time': process.wait_time,
                'turnaround_time': turnaround
            })
        
        # Calculate averages
        avg_wait_time = 0
        avg_turnaround_time = 0
        
        if self.completed_processes:
            avg_wait_time = sum(p.wait_time for p in self.completed_processes) / len(self.completed_processes)
            avg_turnaround_time = sum(p.turnaround_time for p in self.completed_processes) / len(self.completed_processes)
        
        return {
            'algorithm': self.algorithm,
            'time_quantum': self.time_quantum,
            'running_process': self.running_process.pid if self.running_process else None,
            'ready_queue_size': len(self.ready_queue),
            'waiting_queue_size': len(self.waiting_queue),
            'completed_processes': len(self.completed_processes),
            'context_switches': self.context_switches,
            'avg_wait_time': round(avg_wait_time, 2),
            'avg_turnaround_time': round(avg_turnaround_time, 2),
            'gantt_chart': self.gantt_chart[-20:],  # Last 20 entries
            'processes': processes_info
        }

# Global scheduler instance
scheduler = Scheduler(SCHEDULING_ALGORITHM, TIME_QUANTUM)

cpu_anomaly_count = 0
mem_anomaly_count = 0


def find_processes():
    processes = []
    browser_processes = {}
    
    for proc in psutil.process_iter(['pid', 'name', 'memory_info', 'status']):
        try:
            # Non-blocking CPU info - we'll get accurate readings in learn_baseline
            cpu_percent = proc.cpu_percent(interval=None) 
            process_data = {
                'pid': proc.info['pid'],
                'name': proc.info['name'],
                'cpu': cpu_percent,
                'memory_mb': proc.info['memory_info'].rss / 1024 / 1024,
                'status': proc.info['status']
            }
            
            # Group browser processes
            process_name = proc.info['name'].lower()
            if 'chrome' in process_name:
                group_name = 'Google Chrome'
                if group_name not in browser_processes:
                    browser_processes[group_name] = {
                        'name': group_name,
                        'type': 'browser',
                        'processes': [],
                        'total_cpu': 0,
                        'total_memory': 0,
                        'icon': '🌐'
                    }
                browser_processes[group_name]['processes'].append(process_data)
                browser_processes[group_name]['total_cpu'] += process_data['cpu']
                browser_processes[group_name]['total_memory'] += process_data['memory_mb']
                
            elif 'brave' in process_name:
                group_name = 'Brave Browser'
                if group_name not in browser_processes:
                    browser_processes[group_name] = {
                        'name': group_name,
                        'type': 'browser',
                        'processes': [],
                        'total_cpu': 0,
                        'total_memory': 0,
                        'icon': '🦁'
                    }
                browser_processes[group_name]['processes'].append(process_data)
                browser_processes[group_name]['total_cpu'] += process_data['cpu']
                browser_processes[group_name]['total_memory'] += process_data['memory_mb']
                
            elif 'msedge' in process_name or 'edge' in process_name:
                group_name = 'Microsoft Edge'
                if group_name not in browser_processes:
                    browser_processes[group_name] = {
                        'name': group_name,
                        'type': 'browser',
                        'processes': [],
                        'total_cpu': 0,
                        'total_memory': 0,
                        'icon': '📱'
                    }
                browser_processes[group_name]['processes'].append(process_data)
                browser_processes[group_name]['total_cpu'] += process_data['cpu']
                browser_processes[group_name]['total_memory'] += process_data['memory_mb']
                
            elif 'firefox' in process_name:
                group_name = 'Mozilla Firefox'
                if group_name not in browser_processes:
                    browser_processes[group_name] = {
                        'name': group_name,
                        'type': 'browser',
                        'processes': [],
                        'total_cpu': 0,
                        'total_memory': 0,
                        'icon': '🦊'
                    }
                browser_processes[group_name]['processes'].append(process_data)
                browser_processes[group_name]['total_cpu'] += process_data['cpu']
                browser_processes[group_name]['total_memory'] += process_data['memory_mb']
                
            else:
                # Add non-browser processes directly
                processes.append(process_data)
                
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    # Add grouped browser processes
    for browser_group in browser_processes.values():
        processes.append(browser_group)
    
    # Sort by CPU usage (highest first)
    processes.sort(key=lambda x: x.get('total_cpu', x.get('cpu', 0)), reverse=True)
    
    # Add to scheduler for demo
    for p in processes[:5]:  # Limit to 5 processes
        if 'pid' in p:
            process_obj = Process(p['pid'], p['name'])
            scheduler.add_process(process_obj)
    
    return processes


def learn_baseline(processes):
    cpu_samples = []
    mem_samples = []

    # Initialize cpu_percent calculation for all processes
    for p in processes:
        try:
            if p.get('type') != 'browser':
                proc = psutil.Process(p['pid'])
                proc.cpu_percent(interval=None)
        except (psutil.NoSuchProcess, psutil.AccessDenied, KeyError):
            pass

    # Wait once for all samples to accumulate
    time.sleep(1)

    # Collect samples
    for _ in range(2):  # Two rounds of measurement
        total_cpu = 0.0
        total_mem = 0.0

        for p in processes:
            try:
                if p.get('type') == 'browser':
                    total_cpu += p.get('total_cpu', 0)
                    total_mem += p.get('total_memory', 0) * 1024 * 1024
                else:
                    proc = psutil.Process(p['pid'])
                    total_cpu += proc.cpu_percent(interval=None)
                    total_mem += proc.memory_info().rss
            except (psutil.NoSuchProcess, psutil.AccessDenied, KeyError):
                pass

        cpu_samples.append(total_cpu)
        mem_samples.append(total_mem / (1024 * 1024))
        if _ == 0: time.sleep(0.5) # Short wait between rounds

    return statistics.mean(cpu_samples), statistics.mean(mem_samples)


def get_process_data(processes, avg_cpu, avg_mem):
    global cpu_anomaly_count, mem_anomaly_count
    
    # Run scheduler simulation
    scheduler.schedule_next()
    scheduler.execute_time_slice()
    scheduling_info = scheduler.get_system_state()

    total_cpu = 0.0
    total_mem = 0.0

    for p in processes:
        try:
            # Handle both regular processes and browser groups
            if p.get('type') == 'browser':
                # For browser groups, use the aggregated values
                total_cpu += p.get('total_cpu', 0)
                total_mem += p.get('total_memory', 0) * 1024 * 1024  # Convert MB to bytes
            else:
                # For regular processes, get fresh psutil data
                proc = psutil.Process(p['pid'])
                total_cpu += proc.cpu_percent(interval=None) # Non-blocking
                total_mem += proc.memory_info().rss
        except (psutil.NoSuchProcess, psutil.AccessDenied, KeyError):
            pass

    cpu = total_cpu
    mem = total_mem / (1024 * 1024)

    cpu_anomaly = cpu > avg_cpu * ANOMALY_THRESHOLD
    mem_anomaly = mem > avg_mem * ANOMALY_THRESHOLD

    cpu_anomaly_count = cpu_anomaly_count + 1 if cpu_anomaly else 0
    mem_anomaly_count = mem_anomaly_count + 1 if mem_anomaly else 0

    status = "🟢 Normal"
    reason = "System operating normally"
    alert_level = "normal"

    # Check for critical conditions first
    if cpu >= CPU_CRITICAL_THRESHOLD or mem >= MEMORY_CRITICAL_THRESHOLD:
        status = "🔴 Critical"
        if cpu >= CPU_CRITICAL_THRESHOLD and mem >= MEMORY_CRITICAL_THRESHOLD:
            reason = "Critical: CPU spike AND Memory leak detected"
        elif cpu >= CPU_CRITICAL_THRESHOLD:
            reason = f"Critical: CPU spike at {cpu:.1f}%"
        else:
            reason = f"Critical: Memory leak at {mem:.1f}%"
        alert_level = "critical"
    # Check for warning conditions
    elif cpu >= CPU_WARNING_THRESHOLD or mem >= MEMORY_WARNING_THRESHOLD:
        status = "⚠️ Warning"
        if cpu >= CPU_WARNING_THRESHOLD and mem >= MEMORY_WARNING_THRESHOLD:
            reason = f"Warning: High CPU ({cpu:.1f}%) and Memory ({mem:.1f}%)"
        elif cpu >= CPU_WARNING_THRESHOLD:
            reason = f"Warning: High CPU usage at {cpu:.1f}%"
        else:
            reason = f"Warning: High Memory usage at {mem:.1f}%"
        alert_level = "warning"
    # Check for anomaly conditions
    elif cpu_anomaly_count >= CONSECUTIVE_LIMIT and mem_anomaly_count >= CONSECUTIVE_LIMIT:
        status = "⚠️ Warning"
        reason = "Sustained high CPU and memory usage due to multiple active processes"
        alert_level = "warning"
    elif cpu_anomaly_count >= CONSECUTIVE_LIMIT:
        status = "⚠️ Warning"
        reason = "Sustained high CPU usage due to process scheduling overhead"
        alert_level = "warning"
    elif mem_anomaly_count >= CONSECUTIVE_LIMIT:
        status = "⚠️ Warning"
        reason = "Sustained high memory usage due to multiple process queues"
        alert_level = "warning"

    # Get memory management state
    memory_info = memory_manager.get_memory_state()
    
    # Get deadlock detection state
    deadlock_info = deadlock_detector.get_system_state()
    
    # Get AI insights
    ai_insights = ai_analyzer.get_ai_insights(cpu, mem, processes)
    
    return {
        "cpu": round(cpu, 2),
        "memory": round(mem, 2),
        "status": status,
        "reason": reason,
        "alert_level": alert_level,
        "scheduling": scheduling_info,
        "memory_management": memory_info,
        "deadlock_detection": deadlock_info,
        "ai_insights": ai_insights,
        "processes": processes
    }
