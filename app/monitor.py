import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
from collections import deque

logger = logging.getLogger(__name__)


class PriceMonitor:
    def __init__(self, window_sec: int = 300, dedup_sec: int = 600, 
                 thresholds: Dict[str, float] = None, notifier=None):
        self.window_sec = window_sec
        self.dedup_sec = dedup_sec
        self.thresholds = thresholds or {}
        self.notifier = notifier
        
        # Price data storage
        self.price_data: Dict[str, Dict] = {}
        
        # Deduplication tracking
        self.last_notifications: Dict[str, datetime] = {}
        
        # Price history for trend analysis
        self.price_history: Dict[str, deque] = {}
        
        logger.info(f"PriceMonitor initialized with window={window_sec}s, dedup={dedup_sec}s")
        logger.info(f"Thresholds: {self.thresholds}")
    
    async def update_price(self, symbol: str, price: float, timestamp: datetime):
        """Update price for a symbol and check for threshold breaches"""
        
        # Initialize symbol data if needed
        if symbol not in self.price_data:
            self.price_data[symbol] = {
                "current_price": price,
                "last_update": timestamp.isoformat(),
                "first_price": price,
                "first_update": timestamp
            }
            self.price_history[symbol] = deque(maxlen=100)  # Keep last 100 price points
            self.last_notifications[symbol] = timestamp - timedelta(seconds=self.dedup_sec)
        
        # Update current price
        self.price_data[symbol]["current_price"] = price
        self.price_data[symbol]["last_update"] = timestamp.isoformat()
        
        # Add to price history
        self.price_history[symbol].append((timestamp, price))
        
        # Check for threshold breach
        await self.check_threshold(symbol, timestamp)
    
    async def check_threshold(self, symbol: str, current_time: datetime):
        """Check if price change exceeds threshold and send notification if needed"""
        
        if symbol not in self.thresholds:
            return
        
        threshold = self.thresholds[symbol]
        price_history = self.price_history[symbol]
        
        if len(price_history) < 2:
            return
        
        # Calculate price change over the window
        window_start_time = current_time - timedelta(seconds=self.window_sec)
        
        # Find the earliest price within the window
        window_start_price = None
        for timestamp, price in price_history:
            if timestamp >= window_start_time:
                window_start_price = price
                break
        
        if window_start_price is None:
            # If no price in window, use the oldest price available
            if price_history:
                window_start_price = price_history[0][1]
            else:
                return
        
        current_price = self.price_data[symbol]["current_price"]
        
        # Calculate percentage change
        if window_start_price == 0:
            return
        
        change_pct = ((current_price - window_start_price) / window_start_price) * 100
        
        # Check if threshold is breached
        if abs(change_pct) >= threshold:
            direction = "up" if change_pct > 0 else "down"
            
            # Check deduplication
            last_notification = self.last_notifications.get(symbol)
            if last_notification:
                time_since_last = (current_time - last_notification).total_seconds()
                if time_since_last < self.dedup_sec:
                    logger.debug(f"Skipping notification for {symbol} due to deduplication ({time_since_last:.1f}s ago)")
                    return
            
            # Send notification
            await self.send_threshold_notification(symbol, current_price, change_pct, direction, current_time)
            
            # Update last notification time
            self.last_notifications[symbol] = current_time
            
            logger.info(f"Threshold breach detected for {symbol}: {change_pct:.2f}% ({direction})")
    
    async def send_threshold_notification(self, symbol: str, price: float, 
                                        change_pct: float, direction: str, timestamp: datetime):
        """Send threshold breach notification"""
        
        notification_data = {
            "symbol": symbol,
            "price": price,
            "change_pct": change_pct,
            "direction": direction,
            "timestamp": timestamp.isoformat()
        }
        
        if self.notifier:
            success = await self.notifier.send_notification(notification_data)
            if success:
                logger.info(f"Notification sent successfully for {symbol}")
            else:
                logger.error(f"Failed to send notification for {symbol}")
        else:
            logger.warning(f"No notifier configured, would send: {notification_data}")
    
    def get_symbol_status(self, symbol: str) -> Optional[Dict]:
        """Get current status for a symbol"""
        if symbol not in self.price_data:
            return None
        
        data = self.price_data[symbol]
        price_history = self.price_history.get(symbol, deque())
        
        status = {
            "symbol": symbol,
            "current_price": data["current_price"],
            "last_update": data["last_update"],
            "threshold": self.thresholds.get(symbol),
            "data_points": len(price_history)
        }
        
        # Calculate recent change if we have enough data
        if len(price_history) >= 2:
            current_time = datetime.now(timezone.utc)
            window_start_time = current_time - timedelta(seconds=self.window_sec)
            
            window_start_price = None
            for timestamp, price in price_history:
                if timestamp >= window_start_time:
                    window_start_price = price
                    break
            
            if window_start_price:
                change_pct = ((data["current_price"] - window_start_price) / window_start_price) * 100
                status["recent_change_pct"] = change_pct
        
        return status
    
    def get_all_status(self) -> Dict[str, Dict]:
        """Get status for all symbols"""
        return {symbol: self.get_symbol_status(symbol) for symbol in self.price_data.keys()}