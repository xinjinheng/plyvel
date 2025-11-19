import uuid
import time
import threading
from enum import Enum

class TransactionStatus(Enum):
    INITIALIZED = 0
    PREPARING = 1
    PREPARED = 2
    COMMITTING = 3
    COMMITTED = 4
    ROLLING_BACK = 5
    ROLLED_BACK = 6
    FAILED = 7

class IsolationLevel(Enum):
    READ_UNCOMMITTED = 0
    READ_COMMITTED = 1
    REPEATABLE_READ = 2
    SERIALIZABLE = 3

class TransactionIDGenerator:
    """全局唯一事务ID生成器"""
    def __init__(self):
        self.lock = threading.Lock()
        self.node_id = uuid.getnode()  # 使用硬件地址作为节点ID
        self.counter = 0
    
    def generate(self):
        """生成全局唯一的事务ID"""
        with self.lock:
            # 事务ID格式: 时间戳(48位) + 节点ID(48位) + 计数器(16位)
            timestamp = int(time.time() * 1000)  # 毫秒级时间戳
            self.counter = (self.counter + 1) % 65536  # 16位计数器
            txn_id = (timestamp << 64) | (self.node_id << 16) | self.counter
            return txn_id

txn_id_generator = TransactionIDGenerator()

class MVCCVersion:
    """MVCC版本信息"""
    def __init__(self, txn_id, value, is_deleted=False):
        self.txn_id = txn_id
        self.value = value
        self.is_deleted = is_deleted
        self.timestamp = time.time()
        self.visible = False  # 默认不可见，提交后变为可见
        self.committed = False  # 事务提交状态，与visible不同的是，committed表示事务已完成，visible表示对其他事务可见

class MVCCManager:
    """MVCC管理器"""
    def __init__(self, db):
        self.db = db
        self.lock = threading.Lock()
    
    def is_version_visible(self, version, current_txn_id, isolation_level):
        """检查版本是否对当前事务可见
        
        Args:
            version: MVCCVersion对象
            current_txn_id: 当前事务ID
            isolation_level: 隔离级别
            
        Returns:
            bool: 版本是否可见
        """
        if not version:
            return False
        
        # 如果是当前事务的版本，总是可见
        if version.txn_id == current_txn_id:
            return True
        
        # 检查版本是否已提交和可见
        if not version.committed or not version.visible:
            return False
        
        # 获取事务开始时间
        version_txn_time = (version.txn_id >> 64) / 1000.0  # 版本事务的开始时间
        current_txn_time = (current_txn_id >> 64) / 1000.0  # 当前事务的开始时间
        
        if isolation_level == IsolationLevel.READ_UNCOMMITTED:
            return True  # 允许读取所有版本
            
        elif isolation_level == IsolationLevel.READ_COMMITTED:
            # 只能读取已提交的版本
            return True
            
        elif isolation_level == IsolationLevel.REPEATABLE_READ:
            # 只能读取在当前事务开始前已提交的版本
            return version_txn_time < current_txn_time
            
        elif isolation_level == IsolationLevel.SERIALIZABLE:
            # 串行化隔离级别，需要确保事务的完全串行执行
            return version_txn_time < current_txn_time
        
        return False
    
    def encode_key(self, raw_key, txn_id=None):
        """将原始键编码为带版本信息的键"""
        if txn_id is None:
            # 用于查询最新版本
            return raw_key + b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
        # 事务ID是128位整数，转换为16字节
        txn_id_bytes = txn_id.to_bytes(16, byteorder='big')
        return raw_key + b'\x00' + txn_id_bytes
    
    def decode_key(self, encoded_key):
        """将带版本信息的键解码为原始键和事务ID"""
        if b'\x00' not in encoded_key:
            return encoded_key, None
        parts = encoded_key.split(b'\x00', 1)
        raw_key = parts[0]
        txn_id_bytes = parts[1]
        txn_id = int.from_bytes(txn_id_bytes, byteorder='big')
        return raw_key, txn_id
    
    def get_version_chain(self, raw_key, read_options=None):
        """获取键的所有版本链
        
        Args:
            raw_key: 原始键
            read_options: 读取选项
            
        Returns:
            list: MVCCVersion对象列表，按版本从新到旧排序
        """
        version_chain = []
        
        # 编码原始键以获取所有版本的前缀
        prefix = raw_key + b'\x00'
        
        # 使用迭代器获取所有以prefix开头的键
        iterator = self.db.iterator()
        for encoded_key, value in iterator:
            if encoded_key.startswith(prefix):
                _, txn_id = self.decode_key(encoded_key)
                is_deleted = (value == b'')
                version = MVCCVersion(txn_id, value if not is_deleted else b'', is_deleted)
                version_chain.append(version)
            elif encoded_key > prefix:
                # 由于LevelDB的排序特性，超过前缀后就可以停止了
                break
        
        # 按事务ID降序排序（最新版本在前）
        version_chain.sort(key=lambda v: v.txn_id, reverse=True)
        return version_chain
    
    def get_latest_version(self, raw_key, current_txn_id, isolation_level, read_options=None):
        """获取键的最新可见版本
        
        Args:
            raw_key: 原始键
            current_txn_id: 当前事务ID
            isolation_level: 隔离级别
            read_options: 读取选项
            
        Returns:
            MVCCVersion: 最新可见版本，或None
        """
        version_chain = self.get_version_chain(raw_key, read_options)
        
        for version in version_chain:
            if self.is_version_visible(version, current_txn_id, isolation_level):
                return version
        
        return None
    
    def get_version(self, raw_key, txn_id, read_options=None):
        """获取键的指定版本（不检查可见性）
        
        Args:
            raw_key: 原始键
            txn_id: 版本事务ID
            read_options: 读取选项
            
        Returns:
            MVCCVersion: 指定版本，或None
        """
        encoded_key = self.encode_key(raw_key, txn_id)
        value = self.db.get(encoded_key)
        if value is None:
            return None
        is_deleted = (value == b'')
        return MVCCVersion(txn_id, value if not is_deleted else b'', is_deleted)
    
    def get_version_with_visibility(self, raw_key, txn_id, current_txn_id, isolation_level, read_options=None):
        """获取键的指定可见版本
        
        Args:
            raw_key: 原始键
            txn_id: 版本事务ID
            current_txn_id: 当前事务ID
            isolation_level: 隔离级别
            read_options: 读取选项
            
        Returns:
            MVCCVersion: 指定可见版本，或None
        """
        version = self.get_version(raw_key, txn_id, read_options)
        
        # 检查版本可见性
        if version and self.is_version_visible(version, current_txn_id, isolation_level):
            return version
        return None
    
    def put_version(self, raw_key, txn_id, value, write_options=None):
        """写入键的新版本"""
        encoded_key = self.encode_key(raw_key, txn_id)
        self.db.put(encoded_key, value, **(write_options or {}))
        # 新写入的版本默认不可见，需要事务提交后才能变为可见
        version = MVCCVersion(txn_id, value)
        version.visible = False
        version.committed = False
    
    def delete_version(self, raw_key, txn_id, write_options=None):
        """标记键的版本为删除"""
        # 在MVCC中，删除是一个特殊的写入操作
        self.put_version(raw_key, txn_id, b'', write_options=write_options)
        # 标记删除的版本默认不可见，需要事务提交后才能变为可见
        version = MVCCVersion(txn_id, b'', is_deleted=True)
        version.visible = False
        version.committed = False
    
    def commit_version(self, raw_key, txn_id, write_options=None):
        """提交版本，使其对其他事务可见
        
        Args:
            raw_key: 原始键
            txn_id: 事务ID
            write_options: 写入选项
        """
        # 1. 更新最新版本指针
        latest_key = self.encode_key(raw_key)
        self.db.put(latest_key, txn_id.to_bytes(16, byteorder='big'), write_options=write_options)
        
    def cleanup_old_versions(self, ttl=86400):  # 默认保留24小时
        """清理过期版本"""
        current_time = time.time()
        iterator = self.db.iterator()
        keys_to_delete = []
        
        for encoded_key, value in iterator:
            _, txn_id = self.decode_key(encoded_key)
            if txn_id is not None:
                # 解析版本信息
                version = MVCCVersion(txn_id, value)
                if current_time - version.timestamp > ttl:
                    keys_to_delete.append(encoded_key)
        
        # 批量删除过期版本
        if keys_to_delete:
            batch = self.db.write_batch()
            for key in keys_to_delete:
                batch.delete(key)
            batch.write()

def encode_key(raw_key, txn_id=None):
    """全局编码函数"""
    if txn_id is None:
        return raw_key + b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
    txn_id_bytes = txn_id.to_bytes(16, byteorder='big')
    return raw_key + b'\x00' + txn_id_bytes

def decode_key(encoded_key):
    """全局解码函数"""
    if b'\x00' not in encoded_key:
        return encoded_key, None
    parts = encoded_key.split(b'\x00', 1)
    raw_key = parts[0]
    txn_id_bytes = parts[1]
    txn_id = int.from_bytes(txn_id_bytes, byteorder='big')
    return raw_key, txn_id
