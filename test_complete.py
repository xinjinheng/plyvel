import os
import sys
import tempfile
import plyvel
from plyvel.distributed import DistributedDB, TransactionParticipant
from plyvel.transaction import IsolationLevel

def test_distributed_transaction():
    """测试分布式事务功能"""
    
    # 创建三个临时数据库路径
    db_paths = [
        tempfile.mkdtemp(),
        tempfile.mkdtemp(),
        tempfile.mkdtemp()
    ]
    
    try:
        # 创建三个数据库参与者
        participants = []
        for path in db_paths:
            db = plyvel.DB(path, create_if_missing=True)
            participant = TransactionParticipant(db, path)
            participants.append(participant)
        
        # 创建分布式数据库
        distributed_db = DistributedDB(participants)
        
        # 测试1: 基本的分布式事务
        print("测试1: 基本的分布式事务")
        txn_id = distributed_db.begin_transaction()
        distributed_db.put(txn_id, b'key1', b'value1')
        distributed_db.put(txn_id, b'key2', b'value2')
        distributed_db.put(txn_id, b'key3', b'value3')
        
        # 准备事务
        if distributed_db.prepare(txn_id):
            # 提交事务
            if distributed_db.commit(txn_id):
                print("✓ 分布式事务提交成功")
                
                # 验证数据在所有参与者中都存在
                for i, participant in enumerate(participants):
                    value1 = participant.get(txn_id, b'key1')
                    value2 = participant.get(txn_id, b'key2')
                    value3 = participant.get(txn_id, b'key3')
                    
                    if value1 == b'value1' and value2 == b'value2' and value3 == b'value3':
                        print(f"  ✓ 参与者 {i+1} 数据一致")
                    else:
                        print(f"  ✗ 参与者 {i+1} 数据不一致")
            else:
                print("✗ 分布式事务提交失败")
        else:
            print("✗ 分布式事务准备失败")
        
        # 测试2: 回滚分布式事务
        print("\n测试2: 回滚分布式事务")
        txn_id2 = distributed_db.begin_transaction()
        distributed_db.put(txn_id2, b'key4', b'value4')
        distributed_db.put(txn_id2, b'key5', b'value5')
        
        # 准备事务
        if distributed_db.prepare(txn_id2):
            # 回滚事务
            if distributed_db.rollback(txn_id2):
                print("✓ 分布式事务回滚成功")
                
                # 验证数据在所有参与者中都不存在
                for i, participant in enumerate(participants):
                    value4 = participant.get(txn_id2, b'key4')
                    value5 = participant.get(txn_id2, b'key5')
                    
                    if value4 is None and value5 is None:
                        print(f"  ✓ 参与者 {i+1} 数据已回滚")
                    else:
                        print(f"  ✗ 参与者 {i+1} 数据未回滚")
            else:
                print("✗ 分布式事务回滚失败")
        else:
            print("✗ 分布式事务准备失败")
        
        # 测试3: 测试隔离级别
        print("\n测试3: 测试隔离级别")
        
        # 读已提交隔离级别测试
        txn_id3 = distributed_db.begin_transaction(isolation_level=IsolationLevel.READ_COMMITTED)
        distributed_db.put(txn_id3, b'key6', b'value6')
        
        # 在另一个事务中读取，应该读不到未提交的数据
        txn_id4 = distributed_db.begin_transaction(isolation_level=IsolationLevel.READ_COMMITTED)
        value6 = distributed_db.get(txn_id4, b'key6')
        print(f"  读已提交隔离级别 - 未提交数据读取结果: {value6}")
        
        # 提交事务3
        if distributed_db.prepare(txn_id3):
            distributed_db.commit(txn_id3)
            
            # 再次读取，应该能读到已提交的数据
            value6_after_commit = distributed_db.get(txn_id4, b'key6')
            print(f"  读已提交隔离级别 - 提交后数据读取结果: {value6_after_commit}")
            
            if value6 is None and value6_after_commit == b'value6':
                print("  ✓ 读已提交隔离级别测试通过")
            else:
                print("  ✗ 读已提交隔离级别测试失败")
        
        # 测试4: 测试MVCC版本
        print("\n测试4: 测试MVCC版本")
        
        # 多次更新同一个键
        for i in range(5):
            txn_id = distributed_db.begin_transaction()
            distributed_db.put(txn_id, b'key_version', f'value_{i}'.encode())
            if distributed_db.prepare(txn_id):
                distributed_db.commit(txn_id)
        
        # 获取最新版本
        txn_id = distributed_db.begin_transaction()
        latest_value = distributed_db.get(txn_id, b'key_version')
        print(f"  最新版本值: {latest_value}")
        
        # 获取所有版本
        participant = participants[0]
        version_chain = participant.mvcc_manager.get_version_chain(b'key_version')
        print(f"  版本数量: {len(version_chain)}")
        
        for version in version_chain:
            print(f"    版本 {version.txn_id}: 值={version.value}, 已删除={version.is_deleted}, 可见={version.visible}")
        
        print("✓ MVCC版本测试完成")
        
    finally:
        # 清理资源
        for participant in participants:
            participant.db.close()
        
        # 删除临时数据库
        for path in db_paths:
            import shutil
            shutil.rmtree(path)

def test_mvcc_visibility():
    """测试MVCC可见性控制"""
    print("\n=== 测试MVCC可见性控制 ===")
    
    db_path = tempfile.mkdtemp()
    
    try:
        db = plyvel.DB(db_path, create_if_missing=True)
        participant = TransactionParticipant(db, db_path)
        
        # 开启第一个事务并写入数据
        txn_id1 = 1001  # 模拟事务ID
        participant.put(txn_id1, b'key', b'value1')
        
        # 开启第二个事务并写入数据
        txn_id2 = 1002  # 模拟事务ID
        participant.put(txn_id2, b'key', b'value2')
        
        # 提交第一个事务
        participant.commit(txn_id1)
        
        # 使用读已提交隔离级别读取，应该看到value1
        value = participant.get(txn_id2, b'key')
        print(f"读已提交隔离级别读取结果: {value}")
        
        # 提交第二个事务
        participant.commit(txn_id2)
        
        # 再次读取，应该看到value2
        value_after = participant.get(txn_id2, b'key')
        print(f"提交后读取结果: {value_after}")
        
        db.close()
        
    finally:
        import shutil
        shutil.rmtree(db_path)
if __name__ == "__main__":
    test_distributed_transaction()
    test_mvcc_visibility()
    print("\n=== 所有测试完成 ===")