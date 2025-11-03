#!/usr/bin/env python3
"""
Market Monitor Bot - Demo Script
Demonstrates the core functionality without requiring external services
"""

import asyncio
import sys
import os
from datetime import datetime, timezone, timedelta

# Add the app directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.monitor import PriceMonitor
from app.notification import WxPusherNotifier

async def demo_price_monitoring():
    """Demonstrate price monitoring logic"""
    print("🔍 Price Monitoring Demo")
    print("=" * 50)
    
    # Create monitor with low thresholds for demo
    monitor = PriceMonitor(
        window_sec=60,  # 1 minute window for demo
        dedup_sec=30,   # 30 second dedup for demo
        thresholds={'BTCUSDT': 0.5, 'XAUUSD': 0.1}
    )
    
    # Simulate price updates
    base_price = 50000.0
    current_time = datetime.now(timezone.utc)
    
    print(f"Starting price simulation for BTCUSDT at ${base_price}")
    print("Simulating price changes...\n")
    
    # Simulate increasing prices
    for i in range(5):
        price = base_price + (i * 100)  # Increase by $100 each step
        change_pct = ((price - base_price) / base_price) * 100
        
        await monitor.update_price("BTCUSDT", price, current_time)
        
        print(f"Step {i+1}: Price = ${price:.2f} (Change: +{change_pct:.2f}%)")
        
        if change_pct >= monitor.thresholds["BTCUSDT"]:
            print(f"🚨 THRESHOLD BREACH! Would send notification")
        
        current_time += timedelta(seconds=15)
        await asyncio.sleep(0.5)
    
    print(f"\nFinal status for BTCUSDT:")
    status = monitor.get_symbol_status("BTCUSDT")
    if status:
        print(f"  Current Price: ${status['current_price']:.2f}")
        print(f"  Threshold: {status['threshold']}%")
        print(f"  Data Points: {status['data_points']}")

def demo_notification_config():
    """Demonstrate notification configuration"""
    print("\n📱 Notification Configuration Demo")
    print("=" * 50)
    
    notifier = WxPusherNotifier()
    
    print(f"WxPusher App Token configured: {'✅' if notifier.app_token else '❌'}")
    print(f"WxPusher UIDs configured: {len(notifier.uids)}")
    
    if notifier.uids:
        print(f"UIDs: {notifier.uids}")
    
    # Create a sample notification
    sample_notification = {
        "symbol": "BTCUSDT",
        "price": 50500.0,
        "change_pct": 1.0,
        "direction": "up",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    print(f"\nSample notification payload:")
    for key, value in sample_notification.items():
        print(f"  {key}: {value}")

def demo_environment_config():
    """Demonstrate environment configuration"""
    print("\n⚙️ Environment Configuration Demo")
    print("=" * 50)
    
    config_items = [
        ("SYMBOLS", "XAUUSD,BTCUSDT,NAS100"),
        ("WINDOW_SEC", "300"),
        ("DEDUP_SEC", "600"),
        ("POLL_INTERVAL_SEC", "2"),
        ("THRESHOLDS", "XAUUSD:0.30 BTCUSDT:1.00 NAS100:0.50")
    ]
    
    print("Current configuration:")
    for key, default_value in config_items:
        current_value = os.getenv(key, default_value)
        print(f"  {key}: {current_value}")

async def main():
    """Run all demos"""
    print("🤖 Market Monitor Bot - Demo")
    print("=" * 60)
    print("This demo shows the core functionality without external dependencies")
    print("=" * 60)
    
    try:
        # Demo configuration
        demo_environment_config()
        
        # Demo notification setup
        demo_notification_config()
        
        # Demo price monitoring
        await demo_price_monitoring()
        
        print("\n✅ Demo completed successfully!")
        print("\nTo run the full application:")
        print("1. Configure your .env file with WxPusher credentials")
        print("2. Run: docker compose up -d")
        print("3. Check: curl http://localhost:8088/healthz")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)