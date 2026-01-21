"""
🏗️ Next-Level System Monitoring Architecture

Agent (Node/Python)
    ↓
System Calls (/proc, psutil)
    ↓
Backend (API)
    ↓
Database (Logs)
    ↓
Frontend Dashboard

Modular Design • Scalable Monitoring • Microservice-Style Agent
"""

import os
import sys
import json
import time
import sqlite3
import threading
from datetime import datetime
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from pathlib import Path

# ============================================================================
# 🎯 ARCHITECTURE DOCUMENTATION
# ============================================================================

"""
📋 ARCHITECTURE OVERVIEW

🔥 CURRENT ARCHITECTURE (Monolithic):
    Frontend → Local API → OS stats

🚀 NEXT-LEVEL ARCHITECTURE (Microservice):
    Agent (Node/Python)
        ↓
    System Calls (/proc, psutil)
        ↓
    Backend (API)
        ↓
    Database (Logs)
        ↓
    Frontend Dashboard

🏗️ DESIGN PRINCIPLES:
    • Modular Design - Each component has single responsibility
    • Scalable Monitoring - Horizontal scaling with multiple agents
    • Microservice-Style Agent - Independent monitoring services
    • Database Persistence - Long-term data storage and analytics
    • API Gateway - Centralized communication hub
    • Event-Driven Architecture - Real-time data streaming

📊 COMPONENTS:
    1. MonitoringAgent - System metrics collection
    2. SystemCalls - OS abstraction layer
    3. DatabaseLogger - Persistent storage
    4. APIGateway - Request routing
    5. AnalyticsEngine - Data processing
    6. NotificationService - Alert management
"""

# ============================================================================
# 🎯 DATA MODELS
# ============================================================================

@dataclass
class SystemMetric:
    """System metric data model"""
    timestamp: float
    cpu_percent: float
    memory_percent: float
    process_count: int
    disk_usage: float
    network_io: Dict[str, int]
    agent_id: str
    hostname: str

@dataclass
class ProcessMetric:
    """Process-specific metric data model"""
    timestamp: float
    pid: int
    name: str
    cpu_percent: float
    memory_mb: float
    status: str
    agent_id: str

@dataclass
class AlertEvent:
    """Alert event data model"""
    timestamp: float
    level: str  # info, warning, critical
    message: str
    source: str
    metadata: Dict[str, Any]
    agent_id: str

# ============================================================================
# 🔧 SYSTEM CALLS ABSTRACTION LAYER
# ============================================================================

class SystemCallsInterface(ABC):
    """Abstract interface for system calls"""
    
    @abstractmethod
    def get_cpu_usage(self) -> float:
        """Get CPU usage percentage"""
        pass
    
    @abstractmethod
    def get_memory_usage(self) -> float:
        """Get memory usage percentage"""
        pass
    
    @abstractmethod
    def get_process_list(self) -> List[Dict]:
        """Get list of running processes"""
        pass
    
    @abstractmethod
    def get_disk_usage(self) -> float:
        """Get disk usage percentage"""
        pass
    
    @abstractmethod
    def get_network_io(self) -> Dict[str, int]:
        """Get network I/O statistics"""
        pass

class LinuxSystemCalls(SystemCallsInterface):
    """Linux-specific system calls implementation"""
    
    def __init__(self):
        self.proc_path = "/proc"
    
    def get_cpu_usage(self) -> float:
        """Read CPU usage from /proc/stat"""
        try:
            with open(f"{self.proc_path}/stat", 'r') as f:
                lines = f.readlines()
                cpu_line = lines[0].split()
                user, nice, system, idle = map(int, cpu_line[1:5])
                total = user + nice + system + idle
                usage = ((total - idle) / total) * 100
                return round(usage, 2)
        except:
            return 0.0
    
    def get_memory_usage(self) -> float:
        """Read memory usage from /proc/meminfo"""
        try:
            with open(f"{self.proc_path}/meminfo", 'r') as f:
                meminfo = {}
                for line in f:
                    key, value = line.split(':')[:2]
                    meminfo[key] = int(value.strip().split()[0])
                
                total = meminfo['MemTotal']
                available = meminfo['MemAvailable']
                used = total - available
                return round((used / total) * 100, 2)
        except:
            return 0.0
    
    def get_process_list(self) -> List[Dict]:
        """Read process list from /proc"""
        processes = []
        try:
            for pid in os.listdir(self.proc_path):
                if pid.isdigit():
                    try:
                        with open(f"{self.proc_path}/{pid}/stat", 'r') as f:
                            stat_data = f.read().split()
                            pid_num = int(stat_data[0])
                            comm = stat_data[1].strip('()')
                            utime = int(stat_data[13])
                            stime = int(stat_data[14])
                            
                        with open(f"{self.proc_path}/{pid}/status", 'r') as f:
                            for line in f:
                                if line.startswith('VmRSS:'):
                                    memory_kb = int(line.split()[1])
                                    break
                            
                        processes.append({
                            'pid': pid_num,
                            'name': comm,
                            'cpu_time': utime + stime,
                            'memory_kb': memory_kb
                        })
                    except:
                        continue
        except:
            pass
        return processes
    
    def get_disk_usage(self) -> float:
        """Get disk usage percentage"""
        try:
            stat = os.statvfs('/')
            total = stat.f_blocks * stat.f_frsize
            free = stat.f_bavail * stat.f_frsize
            used = total - free
            return round((used / total) * 100, 2)
        except:
            return 0.0
    
    def get_network_io(self) -> Dict[str, int]:
        """Read network I/O from /proc/net/dev"""
        try:
            with open(f"{self.proc_path}/net/dev", 'r') as f:
                lines = f.readlines()[2:]  # Skip header lines
                
                rx_bytes, tx_bytes = 0, 0
                for line in lines:
                    if ':' in line:
                        data = line.split()
                        if not data[0].startswith('lo'):  # Skip loopback
                            rx_bytes += int(data[1])
                            tx_bytes += int(data[9])
                
                return {'rx_bytes': rx_bytes, 'tx_bytes': tx_bytes}
        except:
            return {'rx_bytes': 0, 'tx_bytes': 0}

class CrossPlatformSystemCalls(SystemCallsInterface):
    """Cross-platform system calls using psutil"""
    
    def __init__(self):
        import psutil
        self.psutil = psutil
    
    def get_cpu_usage(self) -> float:
        return self.psutil.cpu_percent(interval=1)
    
    def get_memory_usage(self) -> float:
        memory = self.psutil.virtual_memory()
        return memory.percent
    
    def get_process_list(self) -> List[Dict]:
        processes = []
        for proc in self.psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
            try:
                processes.append({
                    'pid': proc.info['pid'],
                    'name': proc.info['name'],
                    'cpu_percent': proc.info['cpu_percent'],
                    'memory_mb': proc.info['memory_info'].rss / 1024 / 1024
                })
            except:
                continue
        return processes
    
    def get_disk_usage(self) -> float:
        disk = self.psutil.disk_usage('/')
        return (disk.used / disk.total) * 100
    
    def get_network_io(self) -> Dict[str, int]:
        net_io = self.psutil.net_io_counters()
        return {'rx_bytes': net_io.bytes_recv, 'tx_bytes': net_io.bytes_sent}

# ============================================================================
# 🤖 MONITORING AGENT (MICROSERVICE)
# ============================================================================

class MonitoringAgent:
    """Microservice-style monitoring agent"""
    
    def __init__(self, agent_id: str, system_calls: SystemCallsInterface):
        self.agent_id = agent_id
        self.system_calls = system_calls
        self.hostname = os.uname().nodename if hasattr(os, 'uname') else os.environ.get('COMPUTERNAME', 'localhost')
        self.running = False
        self.collection_interval = 2  # seconds
        self.metrics_buffer: List[SystemMetric] = []
        self.buffer_size = 100
    
    def start_monitoring(self):
        """Start the monitoring agent"""
        self.running = True
        print(f"🤖 Agent {self.agent_id} started on {self.hostname}")
        
        while self.running:
            try:
                # Collect system metrics
                metric = SystemMetric(
                    timestamp=time.time(),
                    cpu_percent=self.system_calls.get_cpu_usage(),
                    memory_percent=self.system_calls.get_memory_usage(),
                    process_count=len(self.system_calls.get_process_list()),
                    disk_usage=self.system_calls.get_disk_usage(),
                    network_io=self.system_calls.get_network_io(),
                    agent_id=self.agent_id,
                    hostname=self.hostname
                )
                
                # Add to buffer
                self.metrics_buffer.append(metric)
                
                # Maintain buffer size
                if len(self.metrics_buffer) > self.buffer_size:
                    self.metrics_buffer.pop(0)
                
                # Send to backend (simulated)
                self._send_to_backend(metric)
                
                time.sleep(self.collection_interval)
                
            except Exception as e:
                print(f"❌ Agent {self.agent_id} error: {e}")
                time.sleep(5)
    
    def stop_monitoring(self):
        """Stop the monitoring agent"""
        self.running = False
        print(f"🛑 Agent {self.agent_id} stopped")
    
    def _send_to_backend(self, metric: SystemMetric):
        """Send metrics to backend API"""
        # In real implementation, this would make HTTP request
        print(f"📡 Sending metrics: CPU={metric.cpu_percent}%, MEM={metric.memory_percent}%")
    
    def get_status(self) -> Dict[str, Any]:
        """Get agent status"""
        return {
            'agent_id': self.agent_id,
            'hostname': self.hostname,
            'running': self.running,
            'metrics_collected': len(self.metrics_buffer),
            'collection_interval': self.collection_interval,
            'uptime': time.time() - (self.metrics_buffer[0].timestamp if self.metrics_buffer else time.time())
        }

# ============================================================================
# 🗄️ DATABASE LOGGER
# ============================================================================

class DatabaseLogger:
    """Database persistence layer for monitoring data"""
    
    def __init__(self, db_path: str = "monitoring.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # System metrics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL,
                cpu_percent REAL,
                memory_percent REAL,
                process_count INTEGER,
                disk_usage REAL,
                network_rx INTEGER,
                network_tx INTEGER,
                agent_id TEXT,
                hostname TEXT
            )
        ''')
        
        # Process metrics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS process_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL,
                pid INTEGER,
                name TEXT,
                cpu_percent REAL,
                memory_mb REAL,
                status TEXT,
                agent_id TEXT
            )
        ''')
        
        # Alerts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL,
                level TEXT,
                message TEXT,
                source TEXT,
                metadata TEXT,
                agent_id TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def log_system_metric(self, metric: SystemMetric):
        """Log system metric to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO system_metrics 
            (timestamp, cpu_percent, memory_percent, process_count, disk_usage, 
             network_rx, network_tx, agent_id, hostname)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            metric.timestamp, metric.cpu_percent, metric.memory_percent,
            metric.process_count, metric.disk_usage, metric.network_io['rx_bytes'],
            metric.network_io['tx_bytes'], metric.agent_id, metric.hostname
        ))
        
        conn.commit()
        conn.close()
    
    def log_alert(self, alert: AlertEvent):
        """Log alert to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO alerts 
            (timestamp, level, message, source, metadata, agent_id)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            alert.timestamp, alert.level, alert.message, alert.source,
            json.dumps(alert.metadata), alert.agent_id
        ))
        
        conn.commit()
        conn.close()
    
    def get_metrics_history(self, hours: int = 24) -> List[Dict]:
        """Get metrics history from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cutoff_time = time.time() - (hours * 3600)
        
        cursor.execute('''
            SELECT timestamp, cpu_percent, memory_percent, process_count, 
                   disk_usage, agent_id, hostname
            FROM system_metrics 
            WHERE timestamp > ?
            ORDER BY timestamp DESC
        ''', (cutoff_time,))
        
        results = []
        for row in cursor.fetchall():
            results.append({
                'timestamp': row[0],
                'cpu_percent': row[1],
                'memory_percent': row[2],
                'process_count': row[3],
                'disk_usage': row[4],
                'agent_id': row[5],
                'hostname': row[6]
            })
        
        conn.close()
        return results
    
    def get_alerts_history(self, hours: int = 24) -> List[Dict]:
        """Get alerts history from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cutoff_time = time.time() - (hours * 3600)
        
        cursor.execute('''
            SELECT timestamp, level, message, source, metadata, agent_id
            FROM alerts 
            WHERE timestamp > ?
            ORDER BY timestamp DESC
        ''', (cutoff_time,))
        
        results = []
        for row in cursor.fetchall():
            results.append({
                'timestamp': row[0],
                'level': row[1],
                'message': row[2],
                'source': row[3],
                'metadata': json.loads(row[4]) if row[4] else {},
                'agent_id': row[5]
            })
        
        conn.close()
        return results

# ============================================================================
# 🌐 API GATEWAY
# ============================================================================

class APIGateway:
    """Central API gateway for monitoring system"""
    
    def __init__(self, database: DatabaseLogger):
        self.database = database
        self.agents: Dict[str, MonitoringAgent] = {}
        self.routes = {}
    
    def register_agent(self, agent: MonitoringAgent):
        """Register a monitoring agent"""
        self.agents[agent.agent_id] = agent
        print(f"📡 Registered agent: {agent.agent_id}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status"""
        return {
            'timestamp': time.time(),
            'agents': len(self.agents),
            'agent_status': {aid: agent.get_status() for aid, agent in self.agents.items()},
            'database_status': 'connected' if self.database else 'disconnected'
        }
    
    def get_metrics(self, agent_id: Optional[str] = None, hours: int = 24) -> List[Dict]:
        """Get metrics from database"""
        return self.database.get_metrics_history(hours)
    
    def get_alerts(self, hours: int = 24) -> List[Dict]:
        """Get alerts from database"""
        return self.database.get_alerts_history(hours)

# ============================================================================
# 🚀 ARCHITECTURE FACTORY
# ============================================================================

class ArchitectureFactory:
    """Factory for creating monitoring architecture components"""
    
    @staticmethod
    def create_system_calls(platform: str = "auto") -> SystemCallsInterface:
        """Create appropriate system calls implementation"""
        if platform == "auto":
            platform = "linux" if os.path.exists("/proc") else "cross_platform"
        
        if platform == "linux":
            return LinuxSystemCalls()
        else:
            return CrossPlatformSystemCalls()
    
    @staticmethod
    def create_agent(agent_id: str, platform: str = "auto") -> MonitoringAgent:
        """Create monitoring agent"""
        system_calls = ArchitectureFactory.create_system_calls(platform)
        return MonitoringAgent(agent_id, system_calls)
    
    @staticmethod
    def create_database(db_path: str = "monitoring.db") -> DatabaseLogger:
        """Create database logger"""
        return DatabaseLogger(db_path)
    
    @staticmethod
    def create_api_gateway(database: DatabaseLogger) -> APIGateway:
        """Create API gateway"""
        return APIGateway(database)

# ============================================================================
# 🎯 DEMO: NEXT-LEVEL ARCHITECTURE
# ============================================================================

def demo_architecture():
    """Demonstrate the next-level architecture"""
    print("🏗️ Initializing Next-Level Monitoring Architecture")
    print("=" * 60)
    
    # Create components
    database = ArchitectureFactory.create_database()
    api_gateway = ArchitectureFactory.create_api_gateway(database)
    agent = ArchitectureFactory.create_agent("agent-001", "auto")
    
    # Register agent
    api_gateway.register_agent(agent)
    
    print(f"✅ Database initialized: {database.db_path}")
    print(f"✅ API Gateway created")
    print(f"✅ Agent created: {agent.agent_id}")
    
    # Simulate data collection
    print("\n📊 Simulating data collection...")
    for i in range(5):
        metric = SystemMetric(
            timestamp=time.time(),
            cpu_percent=45.5 + i * 10,
            memory_percent=60.2 + i * 5,
            process_count=120 + i * 5,
            disk_usage=75.0,
            network_io={'rx_bytes': 1000000 * i, 'tx_bytes': 500000 * i},
            agent_id=agent.agent_id,
            hostname=agent.hostname
        )
        
        database.log_system_metric(metric)
        print(f"  📡 Logged metric {i+1}: CPU={metric.cpu_percent}%, MEM={metric.memory_percent}%")
        time.sleep(0.1)
    
    # Get system status
    status = api_gateway.get_system_status()
    print(f"\n📈 System Status: {status['agents']} agents active")
    
    # Get metrics history
    metrics = api_gateway.get_metrics(hours=1)
    print(f"📊 Retrieved {len(metrics)} metrics from database")
    
    print("\n🎉 Next-Level Architecture Demo Complete!")
    print("🚀 Features: Modular • Scalable • Microservice-Style • Database-Backed")

if __name__ == "__main__":
    demo_architecture()
