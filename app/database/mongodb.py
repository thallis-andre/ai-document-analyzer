import motor.motor_asyncio
from pymongo import MongoClient
import os
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)

class MongoDB:
    def __init__(self):
        self.connection_string = os.getenv(
            "MONGODB_URL", 
            "mongodb://mongodb:27017/curriculum_analyzer"
        )
        self.database_name = os.getenv("DATABASE_NAME", "curriculum_analyzer")
        self.client: Optional[motor.motor_asyncio.AsyncIOMotorClient] = None
        self.database = None
        
    async def connect(self):
        try:
            self.client = motor.motor_asyncio.AsyncIOMotorClient(self.connection_string)
            self.database = self.client[self.database_name]
            
            await self.client.admin.command('ping')
            logger.info("Successfully connected to MongoDB")
            
            await self._create_indexes()
            
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {str(e)}")
            raise
    
    async def disconnect(self):
        if self.client:
            self.client.close()
            logger.info("Disconnected from MongoDB")
    
    async def _create_indexes(self):
        try:
            logs_collection = self.database.logs
            
            await logs_collection.create_index("request_id")
            await logs_collection.create_index("user_id")
            await logs_collection.create_index("timestamp")
            
            logger.info("Database indexes created successfully")
            
        except Exception as e:
            logger.error(f"Error creating indexes: {str(e)}")
    
    async def insert_log(self, log_data: Dict[str, Any]) -> bool:
        try:
            logs_collection = self.database.logs
            
            log_entry = {
                "request_id": log_data.get("request_id"),
                "user_id": log_data.get("user_id"),
                "timestamp": log_data.get("timestamp", datetime.now()),
                "query": log_data.get("query"),
                "result": log_data.get("result"),
                "processing_time": log_data.get("processing_time"),
                "files_processed": log_data.get("files_processed", 0),
                "success": log_data.get("success", True),
                "error_message": log_data.get("error_message")
            }
            
            result = await logs_collection.insert_one(log_entry)
            logger.info(f"Log inserted with ID: {result.inserted_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error inserting log: {str(e)}")
            return False
    
    async def get_logs_by_user(self, user_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        try:
            logs_collection = self.database.logs
            
            cursor = logs_collection.find(
                {"user_id": user_id}
            ).sort("timestamp", -1).limit(limit)
            
            logs = await cursor.to_list(length=limit)
            
            for log in logs:
                log["_id"] = str(log["_id"])
            
            return logs
            
        except Exception as e:
            logger.error(f"Error retrieving logs for user {user_id}: {str(e)}")
            return []
    
    async def get_logs_by_request_id(self, request_id: str) -> Optional[Dict[str, Any]]:
        try:
            logs_collection = self.database.logs
            
            log = await logs_collection.find_one({"request_id": request_id})
            
            if log:
                log["_id"] = str(log["_id"])
            
            return log
            
        except Exception as e:
            logger.error(f"Error retrieving log for request {request_id}: {str(e)}")
            return None
    
    async def get_usage_stats(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        try:
            logs_collection = self.database.logs
            
            match_filter = {"user_id": user_id} if user_id else {}
            
            pipeline = [
                {"$match": match_filter},
                {"$group": {
                    "_id": None,
                    "total_requests": {"$sum": 1},
                    "successful_requests": {
                        "$sum": {"$cond": [{"$eq": ["$success", True]}, 1, 0]}
                    },
                    "failed_requests": {
                        "$sum": {"$cond": [{"$eq": ["$success", False]}, 1, 0]}
                    },
                    "total_files_processed": {"$sum": "$files_processed"},
                    "avg_processing_time": {"$avg": "$processing_time"},
                    "queries_with_results": {
                        "$sum": {"$cond": [{"$ne": ["$query", None]}, 1, 0]}
                    },
                    "summary_requests": {
                        "$sum": {"$cond": [{"$eq": ["$query", None]}, 1, 0]}
                    }
                }}
            ]
            
            result = await logs_collection.aggregate(pipeline).to_list(1)
            
            if result:
                stats = result[0]
                stats.pop("_id", None)
                return stats
            else:
                return {
                    "total_requests": 0,
                    "successful_requests": 0,
                    "failed_requests": 0,
                    "total_files_processed": 0,
                    "avg_processing_time": 0,
                    "queries_with_results": 0,
                    "summary_requests": 0
                }
                
        except Exception as e:
            logger.error(f"Error getting usage stats: {str(e)}")
            return {}
    
    async def cleanup_old_logs(self, days_to_keep: int = 90) -> int:
        try:
            from datetime import timedelta
            logs_collection = self.database.logs
            
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            result = await logs_collection.delete_many({
                "timestamp": {"$lt": cutoff_date}
            })
            
            deleted_count = result.deleted_count
            logger.info(f"Cleaned up {deleted_count} old log entries")
            
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up logs: {str(e)}")
            return 0

    async def health_check(self) -> Dict[str, Any]:
        try:
            await self.client.admin.command('ping')
            
            logs_collection = self.database.logs
            total_logs = await logs_collection.count_documents({})
            
            return {
                "status": "healthy",
                "database": self.database_name,
                "total_logs": total_logs,
                "timestamp": datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Database health check failed: {str(e)}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now()
            }

db = MongoDB()