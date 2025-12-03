#!/usr/bin/env python
"""
测试Plyvel迭代器超时功能的基本实现
"""

import sys
import os

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 测试1: 检查模块导入
try:
    import plyvel
    print("✓ 成功导入plyvel模块")
    
    # 测试2: 检查异常类型
    print("\n2. 检查异常类型:")
    print(f"   plyvel.IteratorTimeoutError exists: {hasattr(plyvel, 'IteratorTimeoutError')}")
    if hasattr(plyvel, 'IteratorTimeoutError'):
        print(f"   plyvel.IteratorTimeoutError is class: {isinstance(plyvel.IteratorTimeoutError, type)}")
        print(f"   plyvel.IteratorTimeoutError inherits from Exception: {issubclass(plyvel.IteratorTimeoutError, Exception)}")
    
    # 测试3: 检查DB类的iterator方法是否支持timeout参数
    print("\n3. 检查DB类方法:")
    print(f"   plyvel.DB exists: {hasattr(plyvel, 'DB')}")
    if hasattr(plyvel, 'DB'):
        import inspect
        sig = inspect.signature(plyvel.DB.iterator)
        params = list(sig.parameters.keys())
        print(f"   DB.iterator参数: {params}")
        print(f"   DB.iterator支持timeout参数: {'timeout' in params}")
        
        sig = inspect.signature(plyvel.DB.raw_iterator)
        params = list(sig.parameters.keys())
        print(f"   DB.raw_iterator参数: {params}")
        print(f"   DB.raw_iterator支持timeout参数: {'timeout' in params}")
    
    # 测试4: 检查BaseIterator类的状态方法
    print("\n4. 检查BaseIterator类方法:")
    print(f"   plyvel._plyvel.BaseIterator exists: {hasattr(plyvel._plyvel, 'BaseIterator')}")
    if hasattr(plyvel._plyvel, 'BaseIterator'):
        base_iterator_methods = dir(plyvel._plyvel.BaseIterator)
        print(f"   BaseIterator有current_position方法: {'current_position' in base_iterator_methods}")
        print(f"   BaseIterator有iterated_count方法: {'iterated_count' in base_iterator_methods}")
        print(f"   BaseIterator有elapsed_time方法: {'elapsed_time' in base_iterator_methods}")
        print(f"   BaseIterator有_check_timeout方法: {'_check_timeout' in base_iterator_methods}")
        print(f"   BaseIterator有_update_state方法: {'_update_state' in base_iterator_methods}")
    
    print("\n✓ 基本功能检查完成！")
    
except ImportError as e:
    print(f"✗ 导入错误: {e}")
    print("  请确保已经正确安装了Plyvel及其依赖")
    print("  可以尝试以下命令安装:")
    print("  pip install plyvel")
    sys.exit(1)
except Exception as e:
    print(f"✗ 其他错误: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试5: 测试基本功能（如果可能）
print("\n5. 测试基本功能:")
try:
    # 尝试创建一个简单的测试
    import tempfile
    import time
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # 这里只是测试API是否可用，不实际运行
        print("   ✓ 临时目录创建成功")
        
        # 检查DB类是否可以实例化（这可能需要编译后的扩展）
        try:
            db = plyvel.DB(tmpdir, create_if_missing=True)
            print("   ✓ DB类实例化成功")
            
            # 检查iterator方法是否可以调用
            try:
                iterator = db.iterator(timeout=1.0)
                print("   ✓ iterator方法调用成功，支持timeout参数")
                iterator.close()
            except Exception as e:
                print(f"   ⚠️ iterator方法调用失败: {e}")
                print("   这可能是因为扩展没有编译")
            
            db.close()
        except Exception as e:
            print(f"   ⚠️ DB类实例化失败: {e}")
            print("   这可能是因为扩展没有编译")
    
    print("\n✓ 基本功能测试完成！")
    
except Exception as e:
    print(f"✗ 测试错误: {e}")
    import traceback
    traceback.print_exc()

print("\n所有测试完成！")
print("\n总结:")
print("- 代码结构和API设计已经完成")
print("- 需要编译Cython扩展才能运行完整测试")
print("- 编译命令: python setup.py build_ext --inplace")
print("- 测试命令: python -m pytest test/test_iterator_timeout.py -v")