# 简化的MVCC测试

class MVCCVersion:
    """MVCC版本信息"""
    def __init__(self, txn_id, value, is_deleted=False):
        self.txn_id = txn_id
        self.value = value
        self.is_deleted = is_deleted
        self.timestamp = 0

class MVCCManager:
    """简化的MVCC管理器"""
    def __init__(self):
        self.db = {}
    
    def encode_key(self, raw_key, txn_id=None):
        """将原始键编码为带版本信息的键"""
        if txn_id is None:
            # 用于查询最新版本
            return raw_key + b'\xff' * 16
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
    
    def put_version(self, raw_key, txn_id, value):
        """写入键的新版本"""
        encoded_key = self.encode_key(raw_key, txn_id)
        self.db[encoded_key] = value
    
    def get_latest_version(self, raw_key):
        """获取键的最新版本"""
        # 使用最大可能的事务ID查询
        max_key = self.encode_key(raw_key)
        # 找到所有以raw_key + '\x00'开头的键
        candidate_keys = []
        for key in self.db:
            if key.startswith(raw_key + b'\x00'):
                candidate_keys.append(key)
        
        if not candidate_keys:
            return None
        
        # 找到最大的键（按字节顺序）
        latest_key = max(candidate_keys)
        value = self.db[latest_key]
        _, txn_id = self.decode_key(latest_key)
        is_deleted = (value == b'')
        return MVCCVersion(txn_id, value if not is_deleted else b'', is_deleted)

# 测试
print("Testing MVCC...")
mvcc = MVCCManager()

# 写入版本1
txn_id1 = 123456789
mvcc.put_version(b"key1", txn_id1, b"value1")

# 写入版本2
txn_id2 = 987654321
mvcc.put_version(b"key1", txn_id2, b"value2")

# 获取最新版本
latest = mvcc.get_latest_version(b"key1")
print(f"Latest version: txn_id={latest.txn_id}, value={latest.value}")
assert latest.txn_id == txn_id2
assert latest.value == b"value2"
print("✓ Latest version retrieval works")

# 获取版本1的键
encoded_key = mvcc.encode_key(b"key1", txn_id1)
print(f"Encoded key for version 1: {encoded_key}")

raw_key, decoded_txn_id = mvcc.decode_key(encoded_key)
print(f"Decoded: raw_key={raw_key}, txn_id={decoded_txn_id}")
assert raw_key == b"key1"
assert decoded_txn_id == txn_id1
print("✓ Key encoding/decoding works")

print("✅ All tests passed!")