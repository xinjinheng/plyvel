import plyvel
import time
import os
import shutil

def test_iterator_timeout():
    """Test iterator with timeout parameter."""
    # 创建临时数据库
    db_dir = os.path.join(os.getcwd(), 'test_db')
    if os.path.exists(db_dir):
        shutil.rmtree(db_dir)
    os.makedirs(db_dir)
    
    db = plyvel.DB(db_dir, create_if_missing=True)
    
    # 插入一些数据
    for i in range(10):
        db.put(b'key%d' % i, b'value%d' % i)
    
    print("Testing iterator with timeout...")
    
    # 测试正常迭代不会超时
    try:
        it = db.iterator(timeout=1.0)
        count = 0
        for key, value in it:
            count += 1
        print(f"Normal iteration completed: {count} items")
        it.close()
    except Exception as e:
        print(f"Normal iteration failed: {e}")
    
    # 测试超时情况
    try:
        it = db.iterator(timeout=0.001)
        for key, value in it:
            # 故意延迟以触发超时
            time.sleep(0.01)
        print("Timeout test failed: No timeout occurred")
    except plyvel.IteratorTimeoutError:
        print("Timeout test passed: IteratorTimeoutError was raised")
    except Exception as e:
        print(f"Timeout test failed with unexpected error: {e}")
    finally:
        it.close()
    
    db.close()
    shutil.rmtree(db_dir)

def test_raw_iterator_timeout():
    """Test raw iterator with timeout parameter."""
    # 创建临时数据库
    db_dir = os.path.join(os.getcwd(), 'test_raw_db')
    if os.path.exists(db_dir):
        shutil.rmtree(db_dir)
    os.makedirs(db_dir)
    
    db = plyvel.DB(db_dir, create_if_missing=True)
    
    # 插入一些数据
    for i in range(10):
        db.put(b'key%d' % i, b'value%d' % i)
    
    print("\nTesting raw iterator with timeout...")
    
    # 测试正常迭代不会超时
    try:
        it = db.raw_iterator(timeout=1.0)
        it.seek_to_first()
        count = 0
        while it.valid():
            count += 1
            it.next()
        print(f"Normal raw iteration completed: {count} items")
        it.close()
    except Exception as e:
        print(f"Normal raw iteration failed: {e}")
    
    # 测试超时情况
    try:
        it = db.raw_iterator(timeout=0.001)
        it.seek_to_first()
        while it.valid():
            # 故意延迟以触发超时
            time.sleep(0.01)
            it.next()
        print("Raw timeout test failed: No timeout occurred")
    except plyvel.IteratorTimeoutError:
        print("Raw timeout test passed: IteratorTimeoutError was raised")
    except Exception as e:
        print(f"Raw timeout test failed with unexpected error: {e}")
    finally:
        it.close()
    
    db.close()
    shutil.rmtree(db_dir)

if __name__ == '__main__':
    test_iterator_timeout()
    test_raw_iterator_timeout()
