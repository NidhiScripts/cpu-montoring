#!/usr/bin/env python3
"""
🏗️ Architecture Demo - Next-Level System Monitoring
Run this to demonstrate the microservice architecture
"""

import sys
import os
import time
import threading
from architecture import ArchitectureFactory, SystemMetric, AlertEvent

def run_architecture_demo():
    """Run the complete architecture demonstration"""
    print("🚀 NEXT-LEVEL SYSTEM MONITORING ARCHITECTURE DEMO")
    print("=" * 60)
    
    # 1. Create System Calls Abstraction
    print("\n📡 1. System Calls Abstraction Layer")
    system_calls = ArchitectureFactory.create_system_calls("auto")
    print(f"   ✅ System calls initialized: {type(system_calls).__name__}")
    
    # Test system calls
    cpu_usage = system_calls.get_cpu_usage()
    memory_usage = system_calls.get_memory_usage()
    print(f"   📊 Current CPU: {cpu_usage}% | Memory: {memory_usage}%")
    
    # 2. Create Database Layer
    print("\n🗄️ 2. Database Persistence Layer")
    database = ArchitectureFactory.create_database("demo_monitoring.db")
    print(f"   ✅ Database initialized: {database.db_path}")
    
    # 3. Create Monitoring Agents (Microservices)
    print("\n🤖 3. Microservice-Style Monitoring Agents")
    agents = []
    for i in range(3):
        agent = ArchitectureFactory.create_agent(f"agent-{i+1:03d}")
        agents.append(agent)
        print(f"   ✅ Agent created: {agent.agent_id} on {agent.hostname}")
    
    # 4. Create API Gateway
    print("\n🌐 4. API Gateway")
    api_gateway = ArchitectureFactory.create_api_gateway(database)
    
    # Register all agents
    for agent in agents:
        api_gateway.register_agent(agent)
    
    print(f"   ✅ API Gateway with {len(agents)} registered agents")
    
    # 5. Simulate Data Collection
    print("\n📊 5. Simulating Multi-Agent Data Collection")
    print("   (Collecting metrics from all agents...)")
    
    for round_num in range(5):
        print(f"\n   🔄 Round {round_num + 1}:")
        
        for agent in agents:
            # Simulate different metrics for each agent
            metric = SystemMetric(
                timestamp=time.time(),
                cpu_percent=40 + round_num * 8 + hash(agent.agent_id) % 20,
                memory_percent=50 + round_num * 5 + hash(agent.agent_id) % 15,
                process_count=100 + round_num * 10,
                disk_usage=70 + round_num * 2,
                network_io={'rx_bytes': 1000000 * round_num, 'tx_bytes': 500000 * round_num},
                agent_id=agent.agent_id,
                hostname=agent.hostname
            )
            
            # Log to database
            database.log_system_metric(metric)
            
            # Simulate alerts
            if metric.cpu_percent > 75:
                alert = AlertEvent(
                    timestamp=time.time(),
                    level="warning",
                    message=f"High CPU on {agent.agent_id}: {metric.cpu_percent}%",
                    source="cpu_monitor",
                    metadata={"cpu": metric.cpu_percent, "threshold": 75},
                    agent_id=agent.agent_id
                )
                database.log_alert(alert)
                print(f"      ⚠️  Alert: {alert.message}")
            
            print(f"      📡 {agent.agent_id}: CPU={metric.cpu_percent}%, MEM={metric.memory_percent}%")
        
        time.sleep(0.5)  # Simulate real-time collection
    
    # 6. Demonstrate Scalability
    print("\n📈 6. Scalability Demonstration")
    print("   Adding more agents to show horizontal scaling...")
    
    # Add 2 more agents dynamically
    for i in range(2):
        new_agent = ArchitectureFactory.create_agent(f"agent-{len(agents)+i+1:03d}")
        agents.append(new_agent)
        api_gateway.register_agent(new_agent)
        print(f"   ✅ Dynamically added: {new_agent.agent_id}")
    
    # 7. Show System Status
    print("\n🎯 7. System Status Overview")
    status = api_gateway.get_system_status()
    print(f"   📊 Total Agents: {status['agents']}")
    print(f"   🗄️  Database: {status['database_status']}")
    
    for agent_id, agent_status in status['agent_status'].items():
        print(f"      🤖 {agent_id}: {'Running' if agent_status['running'] else 'Stopped'}")
    
    # 8. Query Historical Data
    print("\n📋 8. Historical Data Query")
    metrics = api_gateway.get_metrics(hours=1)
    alerts = api_gateway.get_alerts(hours=1)
    
    print(f"   📊 Total Metrics: {len(metrics)}")
    print(f"   ⚠️  Total Alerts: {len(alerts)}")
    
    if alerts:
        print("   Recent Alerts:")
        for alert in alerts[:3]:
            print(f"      - {alert['level'].upper()}: {alert['message']}")
    
    # 9. Architecture Benefits
    print("\n🏆 9. Architecture Benefits Demonstrated")
    benefits = [
        "✅ Modular Design - Each component has clear responsibilities",
        "✅ Scalable Monitoring - Added agents dynamically",
        "✅ Microservice-Style - Independent agent operation",
        "✅ Database Persistence - Long-term data storage",
        "✅ API Gateway - Centralized communication hub",
        "✅ Fault Tolerance - Multiple agents prevent single point failure"
    ]
    
    for benefit in benefits:
        print(f"   {benefit}")
    
    print("\n🎉 ARCHITECTURE DEMO COMPLETE!")
    print("🚀 This demonstrates enterprise-grade system monitoring architecture")
    print("📚 Perfect for resume/viva demonstrations!")
    
    # Cleanup
    try:
        os.remove("demo_monitoring.db")
        print("\n🧹 Demo database cleaned up")
    except:
        pass

if __name__ == "__main__":
    run_architecture_demo()
