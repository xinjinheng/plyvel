import threading
import time
from typing import List, Dict
from .transaction import TransactionStatus, IsolationLevel, txn_id_generator, MVCCManager
from .lock import LockManager, LockType
from .transaction_log import TransactionLog

class TransactionCoordinator:
    """事务协调者"""
    def __init__(self):
        self.transactions = {}  # 事务ID -> 事务信息
        self.lock = threading.Lock()
    
    def begin_transaction(self, participants, isolation_level=IsolationLevel.READ_COMMITTED):
        """开始一个新的分布式事务"""
        txn_id = txn_id_generator.generate()
        txn_info = {
            'txn_id': txn_id,
            'status': TransactionStatus.INITIALIZED,
            'participants': participants,
            'isolation_level': isolation_level,
            'start_time': time.time(),
            'prepared_participants': set(),
            'commit_time': None
        }
        with self.lock:
            self.transactions[txn_id] = txn_info
        return txn_id
    
    def prepare(self, txn_id):
        """准备阶段"""
        with self.lock:
            txn_info = self.transactions.get(txn_id)
            if not txn_info or txn_info['status'] != TransactionStatus.INITIALIZED:
                return False
            txn_info['status'] = TransactionStatus.PREPARING
        
        # 向所有参与者发送准备请求
        success = True
        prepared_participants = set()
        
        for participant in txn_info['participants']:
            try:
                if participant.prepare(txn_id):
                    prepared_participants.add(participant)
                else:
                    success = False
                    break
            except Exception:
                success = False
                break
        
        with self.lock:
            txn_info['prepared_participants'] = prepared_participants
            if success and len(prepared_participants) == len(txn_info['participants']):
                txn_info['status'] = TransactionStatus.PREPARED
                return True
            else:
                txn_info['status'] = TransactionStatus.FAILED
                return False
    
    def commit(self, txn_id):
        """提交阶段"""
        with self.lock:
            txn_info = self.transactions.get(txn_id)
            if not txn_info or txn_info['status'] != TransactionStatus.PREPARED:
                return False
            txn_info['status'] = TransactionStatus.COMMITTING
        
        # 向所有参与者发送提交请求
        success = True
        
        for participant in txn_info['participants']:
            try:
                if not participant.commit(txn_id):
                    success = False
                    break
            except Exception:
                success = False
                break
        
        with self.lock:
            if success:
                txn_info['status'] = TransactionStatus.COMMITTED
                txn_info['commit_time'] = time.time()
                return True
            else:
                txn_info['status'] = TransactionStatus.FAILED
                # 回滚所有已提交的参与者
                self.rollback(txn_id)
                return False
    
    def rollback(self, txn_id):
        """回滚阶段"""
        with self.lock:
            txn_info = self.transactions.get(txn_id)
            if not txn_info:
                return False
            txn_info['status'] = TransactionStatus.ROLLING_BACK
        
        # 向所有参与者发送回滚请求
        for participant in txn_info['participants']:
            try:
                participant.rollback(txn_id)
            except Exception:
                # 回滚失败，记录日志
                pass
        
        with self.lock:
            txn_info['status'] = TransactionStatus.ROLLED_BACK
            return True
    
    def get_transaction_status(self, txn_id):
        """获取事务状态"""
        with self.lock:
            txn_info = self.transactions.get(txn_id)
            return txn_info['status'] if txn_info else None

class TransactionParticipant:
    """事务参与者"""
    def __init__(self, db, db_path):
        self.db = db
        self.db_path = db_path
        self.mvcc_manager = MVCCManager(db)
        self.pending_transactions = {}  # 事务ID -> 临时写入集
        self.lock = threading.Lock()
        self.lock_manager = LockManager()  # 锁管理器
        self.txn_log = TransactionLog(db_path)  # 事务日志
    
    def prepare(self, txn_id):
        """准备事务"""
        with self.lock:
            if txn_id not in self.pending_transactions:
                # 没有该事务的临时写入集，可能是只读事务
                return True
            # 检查是否可以提交
            return True  # 简化实现，假设都可以准备成功
    
    def commit(self, txn_id):
        """提交事务"""
        # 记录提交日志
        self.txn_log.write_commit(txn_id)
        
        with self.lock:
            if txn_id not in self.pending_transactions:
                # 释放该事务的所有锁
                self.lock_manager.release_all_locks(txn_id)
                return True  # 只读事务
            
            write_set = self.pending_transactions[txn_id]
            
            # 批量写入所有版本
            batch = self.db.write_batch()
            for raw_key, value in write_set.items():
                encoded_key = self.mvcc_manager.encode_key(raw_key, txn_id)
                batch.put(encoded_key, value)
            
            try:
                batch.write()
                # 更新MVCC最新版本指针
                for raw_key, value in write_set.items():
                    self.mvcc_manager.commit_version(raw_key, txn_id)
                # 清理临时写入集
                del self.pending_transactions[txn_id]
                # 释放该事务的所有锁
                self.lock_manager.release_all_locks(txn_id)
                # 清理事务日志
                self.txn_log.cleanup(txn_id)
                return True
            except Exception as e:
                # 释放该事务的所有锁
                self.lock_manager.release_all_locks(txn_id)
                return False
    
    def rollback(self, txn_id):
        """回滚事务"""
        # 记录回滚日志
        self.txn_log.write_rollback(txn_id)
        
        with self.lock:
            if txn_id in self.pending_transactions:
                del self.pending_transactions[txn_id]
        
        # 释放该事务的所有锁
        self.lock_manager.release_all_locks(txn_id)
        # 清理事务日志
        self.txn_log.cleanup(txn_id)
        return True
    
    def put(self, txn_id, key, value):
        """在事务中写入数据"""
        # 获取写锁
        if not self.lock_manager.acquire_lock(txn_id, key, LockType.WRITE):
            raise Exception(f"Failed to acquire write lock for key: {key}")
        
        with self.lock:
            if txn_id not in self.pending_transactions:
                self.pending_transactions[txn_id] = {}
            self.pending_transactions[txn_id][key] = value
        
        # 记录操作日志
        self.txn_log.write_operation(txn_id, 'put', key, value)
    
    def delete(self, txn_id, key):
        """在事务中删除数据"""
        # 获取写锁
        if not self.lock_manager.acquire_lock(txn_id, key, LockType.WRITE):
            raise Exception(f"Failed to acquire write lock for key: {key}")
        
        with self.lock:
            if txn_id not in self.pending_transactions:
                self.pending_transactions[txn_id] = {}
            self.pending_transactions[txn_id][key] = b''  # 空值表示删除
        
        # 记录操作日志
        self.txn_log.write_operation(txn_id, 'delete', key)
    
    def get(self, txn_id, key, read_options=None):
        """在事务中读取数据"""
        # 首先检查临时写入集
        with self.lock:
            if txn_id in self.pending_transactions and key in self.pending_transactions[txn_id]:
                value = self.pending_transactions[txn_id][key]
                if value == b'':
                    return None  # 已删除
                return value
        
        # 从协调器获取事务信息以确定隔离级别
        # 这里简化处理，实际应从协调器获取
        # 先获取所有参与者，然后获取协调器
        isolation_level = IsolationLevel.READ_COMMITTED
        
        # 从数据库中读取最新可见版本
        version = self.mvcc_manager.get_latest_version(key, txn_id, isolation_level, read_options)
        return version.value if version else None

class DistributedDB:
    """分布式数据库接口"""
    def __init__(self, participants):
        self.participants = participants
        self.coordinator = TransactionCoordinator()
    
    def begin_transaction(self, isolation_level=IsolationLevel.READ_COMMITTED):
        """开始一个新的分布式事务"""
        return self.coordinator.begin_transaction(self.participants, isolation_level)
    
    def prepare(self, txn_id):
        """准备事务"""
        return self.coordinator.prepare(txn_id)
    
    def commit(self, txn_id):
        """提交事务"""
        return self.coordinator.commit(txn_id)
    
    def rollback(self, txn_id):
        """回滚事务"""
        return self.coordinator.rollback(txn_id)
    
    def put(self, txn_id, key, value):
        """在事务中写入数据"""
        for participant in self.participants:
            participant.put(txn_id, key, value)
    
    def delete(self, txn_id, key):
        """在事务中删除数据"""
        for participant in self.participants:
            participant.delete(txn_id, key)
    
    def get(self, txn_id, key, read_options=None):
        """在事务中读取数据"""
        # 从第一个参与者读取数据，简化实现
        return self.participants[0].get(txn_id, key, read_options)
    
    def get_transaction_status(self, txn_id):
        """获取事务状态"""
        return self.coordinator.get_transaction_status(txn_id)
