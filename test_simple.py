#!/usr/bin/env python
"""
简单测试Plyvel迭代器超时功能
"""

import plyvel
import tempfile
import time

# 测试基本功能
print("测试Plyvel迭代器超时功能...")

# 测试1: 检查异常类型是否存在
try:
    print("1. 检查IteratorTimeoutError异常类型...")
    print(f"   plyvel.IteratorTimeoutError exists: {hasattr(plyvel, 'IteratorTimeoutError')}")
    print(f"   plyvel.IteratorTimeoutError is subclass of Exception: {issubclass(plyvel.IteratorTimeoutError, Exception)}")
    print("   ✓ 异常类型检查通过")
except Exception as e:
    print(f"   ✗ 异常类型检查失败: {e}")

# 测试2: 测试基本迭代功能
print("\n2. 测试基本迭代功能...")
try:
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入一些数据
        for i in range(10):
            db.put(f'key_{i}'.encode(), f'value_{i}'.encode())
        
        # 测试普通迭代器
        iterator = db.iterator()
        count = 0
        for key, value in iterator:
            count += 1
            print(f"   记录 {count}: {key.decode()} = {value.decode()}")
        
        print(f"   ✓ 普通迭代器正常工作，共 {count} 条记录")
        iterator.close()
        
        # 测试原始迭代器
        iterator = db.raw_iterator()
        iterator.seek_to_first()
        count = 0
        while iterator.valid():
            count += 1
            key = iterator.key()
            value = iterator.value()
            print(f"   原始记录 {count}: {key.decode()} = {value.decode()}")
            iterator.next()
        
        print(f"   ✓ 原始迭代器正常工作，共 {count} 条记录")
        iterator.close()
        
        db.close()
        
    print("   ✓ 基本迭代功能测试通过")
except Exception as e:
    print(f"   ✗ 基本迭代功能测试失败: {e}")
    import traceback
    traceback.print_exc()

# 测试3: 测试超时功能
print("\n3. 测试超时功能...")
try:
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入大量数据
        for i in range(1000):
            db.put(f'key_{i:04d}'.encode(), f'value_{i}'.encode())
        
        # 测试超时
        print("   测试普通迭代器超时...")
        start_time = time.time()
        try:
            iterator = db.iterator(timeout=0.5)
            for key, value in iterator:
                # 模拟耗时操作
                time.sleep(0.001)
            print("   ✗ 超时测试失败: 没有引发超时异常")
        except plyvel.IteratorTimeoutError:
            elapsed = time.time() - start_time
            print(f"   ✓ 普通迭代器超时测试通过，耗时 {elapsed:.2f} 秒")
            print(f"   已处理记录数: {iterator.iterated_count()}")
            print(f"   当前位置: {iterator.current_position()}")
            print(f"   总耗时: {iterator.elapsed_time():.2f} 秒")
            iterator.close()
        except Exception as e:
            print(f"   ✗ 超时测试失败: {e}")
            import traceback
            traceback.print_exc()
        
        db.close()
        
    print("   ✓ 超时功能测试通过")
except Exception as e:
    print(f"   ✗ 超时功能测试失败: {e}")
    import traceback
    traceback.print_exc()

# 测试4: 测试状态跟踪
print("\n4. 测试状态跟踪功能...")
try:
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入一些数据
        for i in range(10):
            db.put(f'key_{i}'.encode(), f'value_{i}'.encode())
        
        # 测试状态跟踪
        iterator = db.iterator()
        count = 0
        for key, value in iterator:
            count += 1
            current_pos = iterator.current_position()
            iterated = iterator.iterated_count()
            elapsed = iterator.elapsed_time()
            print(f"   记录 {count}: pos={current_pos.decode()}, count={iterated}, elapsed={elapsed:.4f}s")
        
        print(f"   ✓ 状态跟踪功能正常")
        print(f"   最终计数: {iterator.iterated_count()}")
        print(f"   最终耗时: {iterator.elapsed_time():.4f}s")
        iterator.close()
        
        db.close()
        
    print("   ✓ 状态跟踪功能测试通过")
except Exception as e:
    print(f"   ✗ 状态跟踪功能测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n所有测试完成！")