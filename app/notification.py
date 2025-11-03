import os
import httpx
import logging
from datetime import datetime, timezone
from typing import Dict, List

logger = logging.getLogger(__name__)


class WxPusherNotifier:
    def __init__(self):
        self.app_token = os.getenv("WXPUSHER_APP_TOKEN")
        self.uids = os.getenv("WXPUSHER_UIDS", "").split(",")
        self.api_url = "https://wxpusher.zjiecode.com/api/send/message"
        
        if not self.app_token:
            logger.warning("WXPUSHER_APP_TOKEN not configured, notifications will be disabled")
        elif not self.uids or not self.uids[0]:
            logger.warning("WXPUSHER_UIDS not configured, notifications will be disabled")
        else:
            logger.info(f"WxPusher initialized with {len(self.uids)} UIDs")
    
    async def send_notification(self, price_data: Dict) -> bool:
        """Send notification via WxPusher"""
        if not self.app_token or not self.uids or not self.uids[0]:
            logger.warning("WxPusher not properly configured, skipping notification")
            return False
        
        try:
            # Format message
            symbol = price_data["symbol"]
            direction = price_data["direction"]
            change_pct = price_data["change_pct"]
            price = price_data["price"]
            timestamp = price_data["timestamp"]
            
            # Create message content
            direction_emoji = "📈" if direction == "up" else "📉"
            message = f"""{direction_emoji} 市场波动提醒

品种: {symbol}
方向: {"上涨" if direction == "up" else "下跌"}
幅度: {abs(change_pct):.2f}%
价格: {price:.4f}
时间: {timestamp}

请及时关注市场动态！"""
            
            # Send to all UIDs
            success_count = 0
            async with httpx.AsyncClient() as client:
                for uid in self.uids:
                    if not uid.strip():
                        continue
                    
                    payload = {
                        "appToken": self.app_token,
                        "content": message,
                        "summary": f"{symbol} {'上涨' if direction == 'up' else '下跌'} {abs(change_pct):.2f}%",
                        "contentType": 3,  # Text message
                        "topicIds": [],
                        "uids": [uid.strip()],
                        "url": ""
                    }
                    
                    try:
                        response = await client.post(
                            self.api_url,
                            json=payload,
                            timeout=10
                        )
                        response.raise_for_status()
                        
                        result = response.json()
                        if result.get("code") == 1000:
                            success_count += 1
                            logger.info(f"WxPusher notification sent successfully to {uid}")
                        else:
                            logger.error(f"WxPusher API error for {uid}: {result.get('msg', 'Unknown error')}")
                    
                    except Exception as e:
                        logger.error(f"Failed to send WxPusher notification to {uid}: {e}")
            
            return success_count > 0
            
        except Exception as e:
            logger.error(f"Error sending WxPusher notification: {e}")
            return False
    
    async def send_test_message(self, message: str) -> bool:
        """Send a test message"""
        if not self.app_token or not self.uids or not self.uids[0]:
            return False
        
        try:
            async with httpx.AsyncClient() as client:
                for uid in self.uids:
                    if not uid.strip():
                        continue
                    
                    payload = {
                        "appToken": self.app_token,
                        "content": message,
                        "summary": "测试消息",
                        "contentType": 3,
                        "topicIds": [],
                        "uids": [uid.strip()],
                        "url": ""
                    }
                    
                    response = await client.post(
                        self.api_url,
                        json=payload,
                        timeout=10
                    )
                    response.raise_for_status()
                    
                    result = response.json()
                    if result.get("code") == 1000:
                        logger.info(f"Test message sent successfully to {uid}")
                    else:
                        logger.error(f"Test message failed for {uid}: {result.get('msg', 'Unknown error')}")
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error sending test message: {e}")
            return False