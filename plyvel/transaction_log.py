import os
import json
import time
import threading
import base64
from typing import Dict, List, Optional, Any
from .transaction import TransactionStatus


class TransactionLog:
    """事务日志管理器，用于记录事务操作和故障恢复
    
    日志结构：
    {"txn_id": "txn_1234567890", "timestamp": 1234567890.123456, "type": "operation", "operation": "put", "data": {"key": "...", "key_type": "bytes", "value": "...", "value_type": "bytes"}}
    {"txn_id": "txn_1234567890", "timestamp": 1234567890.234567, "type": "prepare", "status": "prepared"}
    {"txn_id": "txn_1234567890", "timestamp": 1234567890.345678, "type": "commit", "status": "committed"}
    """
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.log_dir = os.path.join(db_path, "txn_logs")
        os.makedirs(self.log_dir, exist_ok=True)
        self.log_file = os.path.join(self.log_dir, "txn.log")
        self._lock = threading.Lock()
    
    def write_log(self, txn_id: str, log_type: str, data: Dict):
        """写入日志条目
        
        Args:
            txn_id: 事务ID
            log_type: 日志类型 (operation/prepare/commit/rollback)
            data: 日志数据
        """
        log_entry = {
            "txn_id": txn_id,
            "timestamp": time.time(),
            "type": log_type,
            **data
        }
        
        with self._lock:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(log_entry) + "\n")
    
    def write_operation(self, txn_id: str, operation: str, key, value=None):
        """写入操作日志
        
        Args:
            txn_id: 事务ID
            operation: 操作类型 (put/delete)
            key: 键
            value: 值
        """
        log_data = {}
        
        # 处理键
        if isinstance(key, bytes):
            log_data['key'] = base64.b64encode(key).decode('utf-8')
            log_data['key_type'] = 'bytes'
        else:
            log_data['key'] = key
            log_data['key_type'] = 'str'
        
        # 处理值
        if value is not None:
            if isinstance(value, bytes):
                log_data['value'] = base64.b64encode(value).decode('utf-8')
                log_data['value_type'] = 'bytes'
            else:
                log_data['value'] = value
                log_data['value_type'] = 'str'
        
        self.write_log(txn_id, "operation", {"operation": operation, "data": log_data})
    
    def write_prepare(self, txn_id: str):
        """写入准备日志
        
        Args:
            txn_id: 事务ID
        """
        self.write_log(txn_id, "prepare", {"status": "prepared"})
    
    def write_commit(self, txn_id: str):
        """写入提交日志
        
        Args:
            txn_id: 事务ID
        """
        self.write_log(txn_id, "commit", {"status": "committed"})
    
    def write_rollback(self, txn_id: str):
        """写入回滚日志
        
        Args:
            txn_id: 事务ID
        """
        self.write_log(txn_id, "rollback", {"status": "rolled_back"})
    
    def read_logs(self, txn_id: Optional[str] = None) -> List[Dict]:
        """读取所有日志条目，可按事务ID过滤
        
        Args:
            txn_id: 事务ID（可选）
        
        Returns:
            日志条目列表
        """
        logs = []
        
        with self._lock:
            if os.path.exists(self.log_file):
                with open(self.log_file, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            log_entry = json.loads(line)
                            if txn_id is None or log_entry["txn_id"] == txn_id:
                                logs.append(log_entry)
        
        return logs
    
    def get_transaction_status(self, txn_id: str) -> Optional[str]:
        """获取事务的最终状态
        
        Args:
            txn_id: 事务ID
        
        Returns:
            事务状态 (prepared/committed/rolled_back) 或 None
        """
        logs = self.read_logs(txn_id)
        status = None
        
        for log_entry in logs:
            if log_entry["type"] == "prepare":
                status = "prepared"
            elif log_entry["type"] == "commit":
                status = "committed"
            elif log_entry["type"] == "rollback":
                status = "rolled_back"
        
        return status
    
    def recover(self) -> List[Dict]:
        """故障恢复，返回需要处理的事务信息
        
        Returns:
            需要恢复的事务列表 (txn_id, status, operations)
        """
        all_logs = self.read_logs()
        txn_map = {}  # txn_id -> (status, operations)
        
        # 分组日志
        for log_entry in all_logs:
            txn_id = log_entry["txn_id"]
            
            if txn_id not in txn_map:
                txn_map[txn_id] = (None, [])
            
            status, operations = txn_map[txn_id]
            
            if log_entry["type"] == "operation":
                operations.append(log_entry)
            elif log_entry["type"] in ["prepare", "commit", "rollback"]:
                status = log_entry["type"]
            
            txn_map[txn_id] = (status, operations)
        
        # 收集需要恢复的事务
        recover_txs = []
        for txn_id, (status, operations) in txn_map.items():
            if status is None or status == "prepare":
                # 未完成的事务，需要回滚
                recover_txs.append((txn_id, "rolled_back", operations))
            elif status == "commit" and operations:
                # 已提交但可能未完成的操作，需要重试
                recover_txs.append((txn_id, "committed", operations))
        
        return recover_txs
    
    def decode_data(self, log_data: Dict):
        """解码日志中的数据
        
        Args:
            log_data: 日志数据字典
        
        Returns:
            解码后的键和值
        """
        key = log_data["key"]
        if log_data["key_type"] == "bytes":
            key = base64.b64decode(key.encode('utf-8'))
        
        value = None
        if "value" in log_data:
            value = log_data["value"]
            if log_data["value_type"] == "bytes":
                value = base64.b64decode(value.encode('utf-8'))
        
        return key, value
    
    def cleanup(self, txn_id: str):
        """清理事务日志
        
        Args:
            txn_id: 事务ID
        """
        all_logs = self.read_logs()
        
        with self._lock:
            with open(self.log_file, "w", encoding="utf-8") as f:
                for log_entry in all_logs:
                    if log_entry["txn_id"] != txn_id:
                        f.write(json.dumps(log_entry) + "\n")
    
    def truncate(self):
        """截断日志文件"""
        with self._lock:
            with open(self.log_file, "w", encoding="utf-8") as f:
                f.write("")