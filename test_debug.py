#!/usr/bin/env python3
"""
调试脚本，用于检查导入和基本功能
"""

import sys
print("Python路径:", sys.path)

# 测试基本导入
try:
    import plyvel
    print("导入plyvel成功")
except Exception as e:
    print(f"导入plyvel失败: {e}")

try:
    from plyvel.plyvel.transaction import TransactionStatus, IsolationLevel, txn_id_generator
    print("导入transaction模块成功")
except Exception as e:
    print(f"导入transaction模块失败: {e}")

try:
    from plyvel.plyvel.lock import LockManager, LockType
    print("导入lock模块成功")
except Exception as e:
    print(f"导入lock模块失败: {e}")

try:
    from plyvel.plyvel.transaction_log import TransactionLog
    print("导入transaction_log模块成功")
except Exception as e:
    print(f"导入transaction_log模块失败: {e}")

try:
    from plyvel.plyvel.distributed import TransactionCoordinator, TransactionParticipant
    print("导入distributed模块成功")
except Exception as e:
    print(f"导入distributed模块失败: {e}")

# 测试事务ID生成器
try:
    from plyvel.plyvel.transaction import txn_id_generator
    txn_id = txn_id_generator.generate()
    print(f"生成事务ID成功: {txn_id}")
except Exception as e:
    print(f"生成事务ID失败: {e}")

# 测试LockType
try:
    from plyvel.plyvel.lock import LockType
    print(f"LockType.READ: {LockType.READ}")
    print(f"LockType.WRITE: {LockType.WRITE}")
except Exception as e:
    print(f"测试LockType失败: {e}")

print("调试完成")