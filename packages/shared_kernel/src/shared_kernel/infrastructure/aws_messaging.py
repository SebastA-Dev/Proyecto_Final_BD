"""
Adaptador de mensajería asíncrona para AWS SNS y SQS (con colas FIFO).
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import json
import logging

logger = logging.getLogger(__name__)

class EventPublisher(ABC):
    @abstractmethod
    def publish(self, topic_name: str, event_data: Dict[str, Any], message_group_id: Optional[str] = None, deduplication_id: Optional[str] = None) -> bool:
        pass


class InMemoryEventPublisher(EventPublisher):
    """Publicador en memoria para pruebas automatizadas (TDD)."""
    def __init__(self):
        self.published_events: List[Dict[str, Any]] = []

    def publish(self, topic_name: str, event_data: Dict[str, Any], message_group_id: Optional[str] = None, deduplication_id: Optional[str] = None) -> bool:
        record = {
            "topic": topic_name,
            "data": event_data,
            "message_group_id": message_group_id,
            "deduplication_id": deduplication_id,
        }
        self.published_events.append(record)
        return True

    def clear(self):
        self.published_events.clear()


class AWSSNSEventPublisher(EventPublisher):
    """Publicador de eventos a Amazon SNS (incluye soporte para tópicos FIFO)."""
    def __init__(self, region_name: str = "us-east-1"):
        import boto3
        self.client = boto3.client("sns", region_name=region_name)

    def publish(self, topic_name: str, event_data: Dict[str, Any], message_group_id: Optional[str] = None, deduplication_id: Optional[str] = None) -> bool:
        try:
            kwargs = {
                "TopicArn": topic_name,
                "Message": json.dumps(event_data),
            }
            if message_group_id:
                kwargs["MessageGroupId"] = message_group_id
            if deduplication_id:
                kwargs["MessageDeduplicationId"] = deduplication_id

            response = self.client.publish(**kwargs)
            return bool(response.get("MessageId"))
        except Exception as e:
            logger.error(f"Error publicando en SNS topic {topic_name}: {e}")
            return False
