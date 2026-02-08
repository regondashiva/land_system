from django.conf import settings
from django.utils import timezone
from datetime import datetime
import json
import os
import uuid

# Lazy audit manager - avoids MongoClient init at import if MongoDB unavailable
_audit_manager_instance = None


def get_audit_manager():
    """Return audit manager (MongoDB or file fallback). Lazy init."""
    global _audit_manager_instance
    if _audit_manager_instance is not None:
        return _audit_manager_instance
    use_mongo = getattr(settings, 'AUDIT_USE_MONGODB', False)
    if use_mongo:
        try:
            from pymongo import MongoClient
            _audit_manager_instance = AuditLogManager()
            return _audit_manager_instance
        except Exception as e:
            print(f"MongoDB audit unavailable ({e}), using file fallback")
    _audit_manager_instance = FileFallbackAuditLog()
    return _audit_manager_instance


class FileFallbackAuditLog:
    """Writes audit logs to JSON file when MongoDB is unavailable."""
    
    def __init__(self):
        self.log_dir = getattr(settings, 'BASE_DIR', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.log_file = os.path.join(self.log_dir, 'logs', 'audit_log.jsonl')
        os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
    
    def log_action(self, user_id, user_role, action, resource_type, resource_id,
                   ip_address=None, user_agent=None, details=None, status='SUCCESS'):
        try:
            entry = {
                '_id': str(uuid.uuid4()),
                'user_id': str(user_id),
                'user_role': user_role,
                'action': action,
                'resource_type': resource_type,
                'resource_id': str(resource_id),
                'ip_address': ip_address,
                'user_agent': user_agent,
                'details': details or {},
                'status': status,
                'timestamp': timezone.now().isoformat(),
            }
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry, default=str) + '\n')
            return entry['_id']
        except Exception as e:
            print(f"Failed to log audit entry: {str(e)}")
            return None
    
    def get_user_logs(self, user_id, limit=100, start_date=None, end_date=None):
        return self._read_logs(limit=limit, user_id=str(user_id))
    
    def get_resource_logs(self, resource_type, resource_id, limit=100):
        return self._read_logs(limit=limit, resource_type=resource_type, resource_id=str(resource_id))
    
    def get_action_logs(self, action, limit=100, start_date=None, end_date=None):
        return self._read_logs(limit=limit, action=action)
    
    def get_failed_attempts(self, limit=100, start_date=None):
        return self._read_logs(limit=limit, status='FAILED')
    
    def get_suspicious_activities(self, hours=24):
        return {'suspicious_ips': [], 'multi_user_ips': []}  # Simplified for file backend
    
    def get_audit_summary(self, start_date=None, end_date=None):
        logs = self._read_logs(limit=10000)
        success = sum(1 for l in logs if l.get('status') == 'SUCCESS')
        return {
            'total_actions': len(logs),
            'successful_actions': success,
            'failed_actions': len(logs) - success,
            'unique_user_count': len(set(l.get('user_id') for l in logs if l.get('user_id'))),
        }
    
    def export_logs(self, start_date=None, end_date=None, user_id=None, action=None):
        return self._read_logs(limit=10000, user_id=str(user_id) if user_id else None, action=action)
    
    def _read_logs(self, limit=100, user_id=None, resource_type=None, resource_id=None, action=None, status=None):
        if not os.path.exists(self.log_file):
            return []
        logs = []
        with open(self.log_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    if user_id and entry.get('user_id') != user_id:
                        continue
                    if resource_type and entry.get('resource_type') != resource_type:
                        continue
                    if resource_id and entry.get('resource_id') != resource_id:
                        continue
                    if action and entry.get('action') != action:
                        continue
                    if status and entry.get('status') != status:
                        continue
                    logs.append(entry)
                    if len(logs) >= limit:
                        break
                except json.JSONDecodeError:
                    continue
        return list(reversed(logs))


class AuditLogManager:
    """MongoDB manager for audit logs"""
    
    def __init__(self):
        self.client = MongoClient(settings.MONGO_URI)
        self.db = self.client[settings.MONGO_DB_NAME]
        self.collection = self.db.audit_logs
    
    def log_action(self, user_id, user_role, action, resource_type, resource_id, 
                   ip_address=None, user_agent=None, details=None, status='SUCCESS'):
        """Log an action to MongoDB"""
        try:
            log_entry = {
                '_id': str(uuid.uuid4()),
                'user_id': str(user_id),
                'user_role': user_role,
                'action': action,
                'resource_type': resource_type,
                'resource_id': str(resource_id),
                'ip_address': ip_address,
                'user_agent': user_agent,
                'details': details or {},
                'status': status,
                'timestamp': timezone.now().isoformat(),
                'created_at': datetime.utcnow()
            }
            
            # Insert into MongoDB
            result = self.collection.insert_one(log_entry)
            return str(result.inserted_id)
            
        except Exception as e:
            # Log error but don't fail the main operation
            print(f"Failed to log audit entry: {str(e)}")
            return None
    
    def get_user_logs(self, user_id, limit=100, start_date=None, end_date=None):
        """Get logs for a specific user"""
        query = {'user_id': str(user_id)}
        
        if start_date:
            query['timestamp'] = {'$gte': start_date.isoformat()}
        if end_date:
            if 'timestamp' not in query:
                query['timestamp'] = {}
            query['timestamp']['$lte'] = end_date.isoformat()
        
        logs = list(self.collection.find(query)
                   .sort('timestamp', -1)
                   .limit(limit))
        
        # Convert ObjectId to string for JSON serialization
        for log in logs:
            log['_id'] = str(log['_id'])
        
        return logs
    
    def get_resource_logs(self, resource_type, resource_id, limit=100):
        """Get logs for a specific resource"""
        query = {
            'resource_type': resource_type,
            'resource_id': str(resource_id)
        }
        
        logs = list(self.collection.find(query)
                   .sort('timestamp', -1)
                   .limit(limit))
        
        for log in logs:
            log['_id'] = str(log['_id'])
        
        return logs
    
    def get_action_logs(self, action, limit=100, start_date=None, end_date=None):
        """Get logs for a specific action"""
        query = {'action': action}
        
        if start_date:
            query['timestamp'] = {'$gte': start_date.isoformat()}
        if end_date:
            if 'timestamp' not in query:
                query['timestamp'] = {}
            query['timestamp']['$lte'] = end_date.isoformat()
        
        logs = list(self.collection.find(query)
                   .sort('timestamp', -1)
                   .limit(limit))
        
        for log in logs:
            log['_id'] = str(log['_id'])
        
        return logs
    
    def get_failed_attempts(self, limit=100, start_date=None):
        """Get failed login/operation attempts"""
        query = {'status': 'FAILED'}
        
        if start_date:
            query['timestamp'] = {'$gte': start_date.isoformat()}
        
        logs = list(self.collection.find(query)
                   .sort('timestamp', -1)
                   .limit(limit))
        
        for log in logs:
            log['_id'] = str(log['_id'])
        
        return logs
    
    def get_suspicious_activities(self, hours=24):
        """Get potentially suspicious activities"""
        from datetime import timedelta
        
        start_time = timezone.now() - timedelta(hours=hours)
        
        # Multiple failed logins from same IP
        pipeline = [
            {
                '$match': {
                    'timestamp': {'$gte': start_time.isoformat()},
                    'status': 'FAILED',
                    'action': 'LOGIN'
                }
            },
            {
                '$group': {
                    '_id': '$ip_address',
                    'count': {'$sum': 1},
                    'attempts': {
                        '$push': {
                            'user_id': '$user_id',
                            'timestamp': '$timestamp',
                            'user_agent': '$user_agent'
                        }
                    }
                }
            },
            {
                '$match': {'count': {'$gte': 5}}
            }
        ]
        
        suspicious_ips = list(self.collection.aggregate(pipeline))
        
        # Unusual access patterns (multiple users from same IP)
        user_pipeline = [
            {
                '$match': {
                    'timestamp': {'$gte': start_time.isoformat()},
                    'ip_address': {'$ne': None}
                }
            },
            {
                '$group': {
                    '_id': '$ip_address',
                    'unique_users': {'$addToSet': '$user_id'},
                    'user_count': {'$sum': 1}
                }
            },
            {
                '$match': {'user_count': {'$gte': 3}}
            }
        ]
        
        multi_user_ips = list(self.collection.aggregate(user_pipeline))
        
        return {
            'suspicious_ips': suspicious_ips,
            'multi_user_ips': multi_user_ips
        }
    
    def get_audit_summary(self, start_date=None, end_date=None):
        """Get summary statistics for audit logs"""
        match_stage = {}
        if start_date or end_date:
            match_stage['timestamp'] = {}
            if start_date:
                match_stage['timestamp']['$gte'] = start_date.isoformat()
            if end_date:
                match_stage['timestamp']['$lte'] = end_date.isoformat()
        
        pipeline = []
        if match_stage:
            pipeline.append({'$match': match_stage})
        
        pipeline.extend([
            {
                '$group': {
                    '_id': None,
                    'total_actions': {'$sum': 1},
                    'successful_actions': {
                        '$sum': {'$cond': [{'$eq': ['$status', 'SUCCESS']}, 1, 0]}
                    },
                    'failed_actions': {
                        '$sum': {'$cond': [{'$eq': ['$status', 'FAILED']}, 1, 0]}
                    },
                    'unique_users': {'$addToSet': '$user_id'},
                    'unique_ips': {'$addToSet': '$ip_address'},
                    'actions_by_type': {
                        '$push': {
                            'action': '$action',
                            'count': 1
                        }
                    }
                }
            }
        ])
        
        result = list(self.collection.aggregate(pipeline))
        
        if result:
            summary = result[0]
            summary['unique_user_count'] = len(summary['unique_users'])
            summary['unique_ip_count'] = len(summary['unique_ips'])
            
            # Count actions by type
            action_counts = {}
            for item in summary['actions_by_type']:
                action = item['action']
                action_counts[action] = action_counts.get(action, 0) + 1
            
            summary['action_counts'] = action_counts
            del summary['actions_by_type']
            del summary['unique_users']
            del summary['unique_ips']
            
            return summary
        
        return {}
    
    def export_logs(self, start_date=None, end_date=None, user_id=None, action=None):
        """Export logs for compliance/reporting"""
        query = {}
        
        if start_date:
            query['timestamp'] = {'$gte': start_date.isoformat()}
        if end_date:
            if 'timestamp' not in query:
                query['timestamp'] = {}
            query['timestamp']['$lte'] = end_date.isoformat()
        if user_id:
            query['user_id'] = str(user_id)
        if action:
            query['action'] = action
        
        logs = list(self.collection.find(query).sort('timestamp', -1))
        
        # Convert to exportable format
        export_data = []
        for log in logs:
            export_data.append({
                'timestamp': log.get('timestamp'),
                'user_id': log.get('user_id'),
                'user_role': log.get('user_role'),
                'action': log.get('action'),
                'resource_type': log.get('resource_type'),
                'resource_id': log.get('resource_id'),
                'ip_address': log.get('ip_address'),
                'status': log.get('status'),
                'details': json.dumps(log.get('details', {}))
            })
        
        return export_data

# Backward-compatible alias - use get_audit_manager() for lazy init
class _AuditManagerProxy:
    def __getattr__(self, name):
        return getattr(get_audit_manager(), name)


audit_manager = _AuditManagerProxy()
