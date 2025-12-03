#!/usr/bin/env python
"""
测试Plyvel迭代器的超时控制和异常处理功能
"""

import plyvel
import tempfile
import os
import time
import threading
import pytest


def test_iterator_timeout():
    """测试普通迭代器的超时功能"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入大量数据
        for i in range(10000):
            db.put(f'key_{i:04d}'.encode(), f'value_{i}'.encode())
        
        # 测试超时功能
        with pytest.raises(plyvel.IteratorTimeoutError):
            iterator = db.iterator(timeout=0.1)
            for key, value in iterator:
                # 模拟耗时操作
                time.sleep(0.01)
        
        db.close()


def test_raw_iterator_timeout():
    """测试原始迭代器的超时功能"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入大量数据
        for i in range(10000):
            db.put(f'key_{i:04d}'.encode(), f'value_{i}'.encode())
        
        # 测试超时功能
        with pytest.raises(plyvel.IteratorTimeoutError):
            iterator = db.raw_iterator(timeout=0.1)
            iterator.seek_to_first()
            while iterator.valid():
                # 模拟耗时操作
                time.sleep(0.01)
                iterator.next()
        
        db.close()


def test_iterator_state_tracking():
    """测试迭代器的状态跟踪功能"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入一些数据
        test_data = [(f'key_{i}'.encode(), f'value_{i}'.encode()) for i in range(10)]
        for key, value in test_data:
            db.put(key, value)
        
        # 测试普通迭代器的状态跟踪
        iterator = db.iterator()
        count = 0
        for key, value in iterator:
            count += 1
            assert iterator.current_position() == key
            assert iterator.iterated_count() == count
            assert iterator.elapsed_time() >= 0
        
        assert iterator.iterated_count() == 10
        assert iterator.elapsed_time() >= 0
        iterator.close()
        
        # 测试原始迭代器的状态跟踪
        iterator = db.raw_iterator()
        iterator.seek_to_first()
        count = 0
        while iterator.valid():
            count += 1
            key = iterator.key()
            assert iterator.current_position() == key
            assert iterator.iterated_count() == count
            assert iterator.elapsed_time() >= 0
            iterator.next()
        
        assert iterator.iterated_count() == 10
        assert iterator.elapsed_time() >= 0
        iterator.close()
        
        db.close()


def test_iterator_without_timeout():
    """测试不设置超时的迭代器正常工作"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入一些数据
        test_data = [(f'key_{i}'.encode(), f'value_{i}'.encode()) for i in range(10)]
        for key, value in test_data:
            db.put(key, value)
        
        # 测试普通迭代器
        iterator = db.iterator()
        results = list(iterator)
        assert len(results) == 10
        assert all(key == f'key_{i}'.encode() and value == f'value_{i}'.encode() for i, (key, value) in enumerate(results))
        iterator.close()
        
        # 测试原始迭代器
        iterator = db.raw_iterator()
        iterator.seek_to_first()
        results = []
        while iterator.valid():
            results.append((iterator.key(), iterator.value()))
            iterator.next()
        
        assert len(results) == 10
        assert all(key == f'key_{i}'.encode() and value == f'value_{i}'.encode() for i, (key, value) in enumerate(results))
        iterator.close()
        
        db.close()


def test_prefixed_db_iterator_timeout():
    """测试前缀数据库迭代器的超时功能"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入大量数据
        for i in range(10000):
            db.put(f'prefix1_key_{i:04d}'.encode(), f'value_{i}'.encode())
            db.put(f'prefix2_key_{i:04d}'.encode(), f'value_{i}'.encode())
        
        # 创建前缀数据库
        prefixed_db = db.prefixed_db(b'prefix1_')
        
        # 测试超时功能
        with pytest.raises(plyvel.IteratorTimeoutError):
            iterator = prefixed_db.iterator(timeout=0.1)
            for key, value in iterator:
                # 模拟耗时操作
                time.sleep(0.01)
        
        db.close()


def test_snapshot_iterator_timeout():
    """测试快照迭代器的超时功能"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入大量数据
        for i in range(10000):
            db.put(f'key_{i:04d}'.encode(), f'value_{i}'.encode())
        
        # 创建快照
        snapshot = db.snapshot()
        
        # 测试超时功能
        with pytest.raises(plyvel.IteratorTimeoutError):
            iterator = snapshot.iterator(timeout=0.1)
            for key, value in iterator:
                # 模拟耗时操作
                time.sleep(0.01)
        
        snapshot.close()
        db.close()


def test_iterator_exception_handling():
    """测试迭代器的异常处理机制"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入一些数据
        for i in range(10):
            db.put(f'key_{i}'.encode(), f'value_{i}'.encode())
        
        # 测试在迭代过程中关闭数据库
        iterator = db.iterator()
        
        # 在另一个线程中关闭数据库
        def close_db():
            time.sleep(0.1)
            db.close()
        
        threading.Thread(target=close_db).start()
        
        # 迭代应该会引发异常
        with pytest.raises(RuntimeError):
            for key, value in iterator:
                time.sleep(0.05)
        
        # 测试已关闭的迭代器操作
        with pytest.raises(RuntimeError):
            iterator.next()


def test_reverse_iterator_timeout():
    """测试反向迭代器的超时功能"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入大量数据
        for i in range(10000):
            db.put(f'key_{i:04d}'.encode(), f'value_{i}'.encode())
        
        # 测试反向迭代器超时
        with pytest.raises(plyvel.IteratorTimeoutError):
            iterator = db.iterator(reverse=True, timeout=0.1)
            for key, value in iterator:
                # 模拟耗时操作
                time.sleep(0.01)
        
        db.close()


def test_iterator_timeout_with_prefix():
    """测试带前缀的迭代器超时功能"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入大量数据
        for i in range(10000):
            db.put(f'key_{i:04d}'.encode(), f'value_{i}'.encode())
        
        # 测试带前缀的迭代器超时
        with pytest.raises(plyvel.IteratorTimeoutError):
            iterator = db.iterator(prefix=b'key_5', timeout=0.1)
            for key, value in iterator:
                # 模拟耗时操作
                time.sleep(0.01)
        
        db.close()


def test_iterator_state_after_timeout():
    """测试超时后迭代器的状态"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db = plyvel.DB(tmpdir, create_if_missing=True)
        
        # 插入一些数据
        for i in range(100):
            db.put(f'key_{i:04d}'.encode(), f'value_{i}'.encode())
        
        # 测试超时后迭代器的状态
        iterator = db.iterator(timeout=0.1)
        try:
            for key, value in iterator:
                time.sleep(0.02)
        except plyvel.IteratorTimeoutError:
            # 超时后检查状态
            assert iterator.iterated_count() > 0
            assert iterator.elapsed_time() >= 0.1
            assert iterator.current_position() is not None
        finally:
            iterator.close()
        
        db.close()


if __name__ == '__main__':
    # 运行所有测试
    test_functions = [
        test_iterator_timeout,
        test_raw_iterator_timeout,
        test_iterator_state_tracking,
        test_iterator_without_timeout,
        test_prefixed_db_iterator_timeout,
        test_snapshot_iterator_timeout,
        test_iterator_exception_handling,
        test_reverse_iterator_timeout,
        test_iterator_timeout_with_prefix,
        test_iterator_state_after_timeout,
    ]
    
    for test_func in test_functions:
        print(f"Running {test_func.__name__}...")
        try:
            test_func()
            print(f"✓ {test_func.__name__} passed")
        except Exception as e:
            print(f"✗ {test_func.__name__} failed: {e}")
        print()
    
    print("All tests completed!")