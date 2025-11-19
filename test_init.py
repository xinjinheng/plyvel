#!/usr/bin/env python3
"""
测试所有模块的导入
"""

# 添加当前目录到Python路径
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("测试Python路径:")
for path in sys.path:
    print(f"  {path}")
print()

# 测试直接导入
print("测试直接导入:")
try:
    from plyvel import DB
    print("  ✓ 导入DB成功")
except Exception as e:
    print(f"  ✗ 导入DB失败: {e}")

try:
    from plyvel.plyvel.lock import LockManager, LockType
    print(f"  ✓ 导入LockManager成功，LockType={LockType}")
except Exception as e:
    print(f"  ✗ 导入LockManager失败: {e}")

try:
    from plyvel.plyvel.transaction_log import TransactionLog
    print(f"  ✓ 导入TransactionLog成功")
except Exception as e:
    print(f"  ✗ 导入TransactionLog失败: {e}")

try:
    from plyvel.plyvel.transaction import (TransactionStatus, IsolationLevel,
                                           MVCCManager, txn_id_generator)
    print(f"  ✓ 导入transaction模块成功，TransactionStatus={TransactionStatus}")
except Exception as e:
    print(f"  ✗ 导入transaction模块失败: {e}")

try:
    from plyvel.plyvel.distributed import TransactionCoordinator, TransactionParticipant, DistributedDB
    print(f"  ✓ 导入distributed模块成功，TransactionCoordinator={TransactionCoordinator}")
except Exception as e:
    print(f"  ✗ 导入distributed模块失败: {e}")

print()
print("测试模块内部依赖:")

# 测试TransactionLog内部依赖
try:
    from plyvel.plyvel.transaction_log import TransactionLog
    print(f"  ✓ TransactionLog内部依赖正常")
except Exception as e:
    print(f"  ✗ TransactionLog内部依赖错误: {e}")
    import traceback
    traceback.print_exc()

print()
print("所有导入测试完成")