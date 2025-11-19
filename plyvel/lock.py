import threading
from enum import Enum
from typing import Dict, Set


class LockType(Enum):
    READ = "READ"
    WRITE = "WRITE"


class LockManager:
    """锁管理器，支持乐观锁和悲观锁机制
    
    实现了读写锁分离，支持事务级别的锁管理
    """
    
    def __init__(self):
        self._lock = threading.Lock()  # 保护内部数据结构的锁
        self._read_locks = {}  # key -> set(txn_id)
        self._write_locks = {}  # key -> txn_id
        self._txn_locks = {}  # txn_id -> set((key, LockType))
    
    def acquire_lock(self, txn_id: str, key: bytes, lock_type: LockType) -> bool:
        """获取锁
        
        Args:
            txn_id: 事务ID
            key: 要锁定的键
            lock_type: 锁类型
            
        Returns:
            bool: 是否成功获取锁
        """
        with self._lock:
            if lock_type == LockType.READ:
                # 检查是否有写锁
                if key in self._write_locks and self._write_locks[key] != txn_id:
                    return False
                
                # 获取读锁
                if key not in self._read_locks:
                    self._read_locks[key] = set()
                self._read_locks[key].add(txn_id)
                
                # 记录事务的锁
                if txn_id not in self._txn_locks:
                    self._txn_locks[txn_id] = set()
                self._txn_locks[txn_id].add((key, LockType.READ))
                return True
            
            elif lock_type == LockType.WRITE:
                # 检查是否有其他锁
                if (key in self._write_locks and self._write_locks[key] != txn_id) or 
                   (key in self._read_locks and len(self._read_locks[key]) > (1 if txn_id in self._read_locks[key] else 0)):
                    return False
                
                # 获取写锁
                self._write_locks[key] = txn_id
                
                # 记录事务的锁
                if txn_id not in self._txn_locks:
                    self._txn_locks[txn_id] = set()
                self._txn_locks[txn_id].add((key, LockType.WRITE))
                return True
            
            return False
    
    def release_lock(self, txn_id: str, key: bytes, lock_type: LockType) -> bool:
        """释放锁
        
        Args:
            txn_id: 事务ID
            key: 要释放的键
            lock_type: 锁类型
            
        Returns:
            bool: 是否成功释放锁
        """
        with self._lock:
            try:
                if lock_type == LockType.READ:
                    if key in self._read_locks and txn_id in self._read_locks[key]:
                        self._read_locks[key].remove(txn_id)
                        if not self._read_locks[key]:
                            del self._read_locks[key]
                
                elif lock_type == LockType.WRITE:
                    if key in self._write_locks and self._write_locks[key] == txn_id:
                        del self._write_locks[key]
                
                # 更新事务锁记录
                if txn_id in self._txn_locks:
                    lock_entry = (key, lock_type)
                    if lock_entry in self._txn_locks[txn_id]:
                        self._txn_locks[txn_id].remove(lock_entry)
                        if not self._txn_locks[txn_id]:
                            del self._txn_locks[txn_id]
                
                return True
            except KeyError:
                return False
    
    def release_all_locks(self, txn_id: str) -> bool:
        """释放事务的所有锁
        
        Args:
            txn_id: 事务ID
            
        Returns:
            bool: 是否成功释放所有锁
        """
        with self._lock:
            if txn_id not in self._txn_locks:
                return True
            
            locks_to_release = list(self._txn_locks[txn_id])
            
            for key, lock_type in locks_to_release:
                self.release_lock(txn_id, key, lock_type)
            
            return True
    
    def has_lock(self, txn_id: str, key: bytes, lock_type: LockType) -> bool:
        """检查事务是否拥有指定的锁
        
        Args:
            txn_id: 事务ID
            key: 键
            lock_type: 锁类型
            
        Returns:
            bool: 是否拥有锁
        """
        with self._lock:
            if txn_id not in self._txn_locks:
                return False
            
            return (key, lock_type) in self._txn_locks[txn_id]
    
    def get_locks(self, txn_id: str) -> Set[tuple]:
        """获取事务的所有锁
        
        Args:
            txn_id: 事务ID
            
        Returns:
            锁集合
        """
        with self._lock:
            return self._txn_locks.get(txn_id, set()).copy()
    
    def is_locked(self, key: bytes, lock_type: LockType = None) -> bool:
        """检查键是否被锁定
        
        Args:
            key: 键
            lock_type: 锁类型（可选，默认检查所有锁）
            
        Returns:
            bool: 是否被锁定
        """
        with self._lock:
            if lock_type is None:
                return key in self._read_locks or key in self._write_locks
            
            if lock_type == LockType.READ:
                return key in self._write_locks
            
            if lock_type == LockType.WRITE:
                return key in self._write_locks or (key in self._read_locks and len(self._read_locks[key]) > 0)
            
            return False