#!/usr/bin/env python3
"""
简单测试脚本，用于验证Plyvel分布式事务与MVCC实现
"""

import plyvel
import os
import shutil
from plyvel.plyvel.distributed import TransactionCoordinator, TransactionParticipant
from plyvel.plyvel.transaction import IsolationLevel

# 测试数据库路径
test_db_path1 = "./test_db1"
test_db_path2 = "./test_db2"

# 清理旧的测试数据
def cleanup_test_data():
    if os.path.exists(test_db_path1):
        shutil.rmtree(test_db_path1)
    if os.path.exists(test_db_path2):
        shutil.rmtree(test_db_path2)

# 初始化测试数据
def init_test_data():
    cleanup_test_data()
    
    # 创建两个数据库实例
    db1 = plyvel.DB(test_db_path1, create_if_missing=True)
    db2 = plyvel.DB(test_db_path2, create_if_missing=True)
    
    # 创建事务参与者
    participant1 = TransactionParticipant(db1, test_db_path1)
    participant2 = TransactionParticipant(db2, test_db_path2)
    
    return db1, db2, participant1, participant2

def test_distributed_transaction():
    """测试分布式事务的基本功能"""
    print("=== 测试分布式事务 ===")
    
    db1, db2, participant1, participant2 = init_test_data()
    
    try:
        # 创建事务协调者
        coordinator = TransactionCoordinator()
        
        # 开始事务
        txn_id = coordinator.begin_transaction(
            [participant1, participant2],
            IsolationLevel.READ_COMMITTED
        )
        print(f"事务开始，ID: {txn_id}")
        
        # 在两个参与者上执行写入操作
        participant1.put(txn_id, b"key1", b"value1")
        participant2.put(txn_id, b"key2", b"value2")
        
        print("执行操作完成")
        
        # 准备阶段
        if coordinator.prepare(txn_id):
            print("准备阶段成功")
            
            # 提交阶段
            if coordinator.commit(txn_id):
                print("提交阶段成功，事务完成")
                
                # 验证数据
                value1 = db1.get(b"key1")
                value2 = db2.get(b"key2")
                print(f"验证结果: db1[key1] = {value1}, db2[key2] = {value2}")
            else:
                print("提交阶段失败")
        else:
            print("准备阶段失败，回滚事务")
            coordinator.rollback(txn_id)
            
    except Exception as e:
        print(f"测试失败: {e}")
    finally:
        db1.close()
        db2.close()
        cleanup_test_data()

def test_transaction_rollback():
    """测试事务回滚功能"""
    print("\n=== 测试事务回滚 ===")
    
    db1, db2, participant1, participant2 = init_test_data()
    
    try:
        # 创建事务协调者
        coordinator = TransactionCoordinator()
        
        # 开始事务
        txn_id = coordinator.begin_transaction(
            [participant1, participant2],
            IsolationLevel.READ_COMMITTED
        )
        print(f"事务开始，ID: {txn_id}")
        
        # 执行操作
        participant1.put(txn_id, b"key1", b"value1")
        participant2.put(txn_id, b"key2", b"value2")
        
        # 回滚事务
        if coordinator.rollback(txn_id):
            print("回滚成功")
            
            # 验证数据是否被回滚
            value1 = db1.get(b"key1")
            value2 = db2.get(b"key2")
            print(f"验证结果: db1[key1] = {value1}, db2[key2] = {value2}")
            assert value1 is None, "db1中的数据未回滚"
            assert value2 is None, "db2中的数据未回滚"
            print("回滚验证成功")
        else:
            print("回滚失败")
            
    except Exception as e:
        print(f"测试失败: {e}")
    finally:
        db1.close()
        db2.close()
        cleanup_test_data()

if __name__ == "__main__":
    test_distributed_transaction()
    test_transaction_rollback()
    print("\n所有测试完成!")