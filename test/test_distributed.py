import sys
import os
sys.path.insert(0, os.path.abspath('..'))

import plyvel
import tempfile
import time
from plyvel import DistributedDB, TransactionParticipant, IsolationLevel

def test_mvcc_basic():
    """测试MVCC基本功能"""
    print("=== Testing MVCC basic functionality ===")
    
    # 创建临时数据库
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        mvcc = plyvel.MVCCManager(db)
        
        # 写入版本1
        txn_id1 = 123456789
        mvcc.put_version(b"key1", txn_id1, b"value1")
        
        # 写入版本2
        txn_id2 = 987654321
        mvcc.put_version(b"key1", txn_id2, b"value2")
        
        # 获取最新版本
        latest = mvcc.get_latest_version(b"key1")
        assert latest.txn_id == txn_id2
        assert latest.value == b"value2"
        print("✓ Latest version retrieval works")
        
        # 获取指定版本
        version1 = mvcc.get_version(b"key1", txn_id1)
        assert version1.txn_id == txn_id1
        assert version1.value == b"value1"
        print("✓ Specific version retrieval works")
        
        # 解码键
        encoded_key = mvcc.encode_key(b"key1", txn_id1)
        raw_key, decoded_txn_id = mvcc.decode_key(encoded_key)
        assert raw_key == b"key1"
        assert decoded_txn_id == txn_id1
        print("✓ Key encoding/decoding works")
        
        db.close()
    
    print("=== MVCC basic functionality test passed ===\n")

def test_distributed_transaction():
    """测试分布式事务"""
    print("=== Testing distributed transaction ===")
    
    # 创建两个临时数据库作为参与者
    tmpdir1 = tempfile.mkdtemp()
    tmpdir2 = tempfile.mkdtemp()
    
    try:
        db1 = plyvel.DB(tmpdir1, create_if_missing=True)
        db2 = plyvel.DB(tmpdir2, create_if_missing=True)
        
        participant1 = TransactionParticipant(db1)
        participant2 = TransactionParticipant(db2)
        
        # 创建分布式数据库
        distributed_db = DistributedDB([participant1, participant2])
        
        # 开始事务
        txn_id = distributed_db.begin_transaction(IsolationLevel.READ_COMMITTED)
        print(f"✓ Transaction {txn_id} started")
        
        # 写入数据
        distributed_db.put(txn_id, b"key1", b"value1")
        distributed_db.put(txn_id, b"key2", b"value2")
        print(f"✓ Data written in transaction {txn_id}")
        
        # 准备事务
        if distributed_db.prepare(txn_id):
            print(f"✓ Transaction {txn_id} prepared")
            
            # 提交事务
            if distributed_db.commit(txn_id):
                print(f"✓ Transaction {txn_id} committed")
                
                # 验证数据
                value1 = participant1.get(None, b"key1")
                value2 = participant2.get(None, b"key2")
                
                assert value1 == b"value1"
                assert value2 == b"value2"
                print("✓ Data persisted correctly")
            else:
                print(f"✗ Transaction {txn_id} commit failed")
                raise AssertionError("Commit failed")
        else:
            print(f"✗ Transaction {txn_id} prepare failed")
            raise AssertionError("Prepare failed")
        
        # 测试回滚
        txn_id2 = distributed_db.begin_transaction()
        distributed_db.put(txn_id2, b"key3", b"value3")
        distributed_db.rollback(txn_id2)
        print(f"✓ Transaction {txn_id2} rolled back")
        
        # 验证回滚
        value3 = participant1.get(None, b"key3")
        assert value3 is None
        print("✓ Rollback worked correctly")
        
        db1.close()
        db2.close()
        
    finally:
        # 清理
        for tmpdir in [tmpdir1, tmpdir2]:
            if os.path.exists(tmpdir):
                for root, dirs, files in os.walk(tmpdir, topdown=False):
                    for name in files:
                        os.remove(os.path.join(root, name))
                    for name in dirs:
                        os.rmdir(os.path.join(root, name))
                os.rmdir(tmpdir)
    
    print("=== Distributed transaction test passed ===\n")

def test_isolation_levels():
    """测试隔离级别"""
    print("=== Testing isolation levels ===")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        participant = TransactionParticipant(db)
        distributed_db = DistributedDB([participant])
        
        # 测试读已提交隔离级别
        txn_id1 = distributed_db.begin_transaction(IsolationLevel.READ_COMMITTED)
        distributed_db.put(txn_id1, b"key1", b"value1")
        
        # 在另一个事务中读取
        txn_id2 = distributed_db.begin_transaction(IsolationLevel.READ_COMMITTED)
        value = distributed_db.get(txn_id2, b"key1")
        assert value is None  # 读已提交隔离级别下不可见
        print("✓ Read committed isolation level works")
        
        # 提交第一个事务
        distributed_db.prepare(txn_id1)
        distributed_db.commit(txn_id1)
        
        # 再次读取
        value = distributed_db.get(txn_id2, b"key1")
        assert value == b"value1"  # 现在可见
        print("✓ Committed data is visible")
        
        distributed_db.rollback(txn_id2)
        db.close()
    
    print("=== Isolation levels test passed ===\n")

if __name__ == "__main__":
    test_mvcc_basic()
    test_distributed_transaction()
    test_isolation_levels()
    print("✅ All tests passed!")