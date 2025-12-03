# Plyvel 迭代器超时控制与异常处理指南

## 概述

Plyvel 现在为迭代器（包括普通迭代器和原始迭代器）提供了完善的超时控制和异常处理机制。这些功能可以帮助您避免迭代操作无限期阻塞，并在异常发生时正确处理和释放资源。

## 主要特性

1. **超时控制**：允许为迭代操作设置最大超时时间
2. **异常处理**：增强的异常处理机制，包括新的 `IteratorTimeoutError` 异常类型
3. **状态跟踪**：跟踪迭代器的当前位置、已迭代数量和耗时等信息
4. **安全退出**：确保在超时或异常发生时正确释放资源

## 使用方法

### 1. 基本超时控制

您可以在创建迭代器时通过 `timeout` 参数设置超时时间（以秒为单位）：

```python
import plyvel
import time

# 打开数据库
db = plyvel.DB('./mydb', create_if_missing=True)

# 插入一些数据
for i in range(10000):
    db.put(f'key_{i:04d}'.encode(), f'value_{i}'.encode())

# 使用超时迭代器
print("开始迭代...")
try:
    # 设置超时时间为 1 秒
    iterator = db.iterator(timeout=1.0)
    for key, value in iterator:
        # 模拟耗时操作
        time.sleep(0.001)
        print(f"处理: {key.decode()}")
except plyvel.IteratorTimeoutError:
    print(f"迭代超时！已处理 {iterator.iterated_count()} 条记录，耗时 {iterator.elapsed_time():.2f} 秒")
finally:
    iterator.close()
    db.close()
```

### 2. 原始迭代器超时

原始迭代器也支持超时控制：

```python
import plyvel
import time

db = plyvel.DB('./mydb', create_if_missing=True)

try:
    # 设置超时时间为 0.5 秒
    iterator = db.raw_iterator(timeout=0.5)
    iterator.seek_to_first()
    
    while iterator.valid():
        key = iterator.key()
        value = iterator.value()
        # 模拟耗时操作
        time.sleep(0.001)
        print(f"处理: {key.decode()}")
        iterator.next()
        
except plyvel.IteratorTimeoutError:
    print(f"原始迭代器超时！已处理 {iterator.iterated_count()} 条记录")
finally:
    iterator.close()
    db.close()
```

### 3. 状态跟踪

迭代器提供了以下状态跟踪方法：

- `current_position()`: 返回当前迭代位置的键
- `iterated_count()`: 返回已迭代的记录数量
- `elapsed_time()`: 返回迭代操作的耗时（秒）

```python
import plyvel
import time

db = plyvel.DB('./mydb', create_if_missing=True)

# 插入一些数据
for i in range(100):
    db.put(f'key_{i}'.encode(), f'value_{i}'.encode())

iterator = db.iterator()
count = 0

for key, value in iterator:
    count += 1
    if count % 10 == 0:
        print(f"已处理 {count} 条记录")
        print(f"当前位置: {iterator.current_position().decode()}")
        print(f"耗时: {iterator.elapsed_time():.4f} 秒")

print(f"\n总处理记录: {iterator.iterated_count()}")
print(f"总耗时: {iterator.elapsed_time():.4f} 秒")

iterator.close()
db.close()
```

### 4. 前缀数据库和快照迭代器

超时控制也适用于前缀数据库和快照迭代器：

```python
import plyvel
import time

db = plyvel.DB('./mydb', create_if_missing=True)

# 插入带前缀的数据
for i in range(1000):
    db.put(f'prefix1_key_{i:04d}'.encode(), f'value_{i}'.encode())
    db.put(f'prefix2_key_{i:04d}'.encode(), f'value_{i}'.encode())

# 前缀数据库迭代器超时
try:
    prefixed_db = db.prefixed_db(b'prefix1_')
    iterator = prefixed_db.iterator(timeout=0.5)
    for key, value in iterator:
        time.sleep(0.001)
        print(f"前缀迭代: {key.decode()}")
except plyvel.IteratorTimeoutError:
    print(f"前缀迭代器超时！")

# 快照迭代器超时
try:
    snapshot = db.snapshot()
    iterator = snapshot.iterator(timeout=0.5)
    for key, value in iterator:
        time.sleep(0.001)
        print(f"快照迭代: {key.decode()}")
except plyvel.IteratorTimeoutError:
    print(f"快照迭代器超时！")

prefixed_db.close()
snapshot.close()
db.close()
```

### 5. 反向迭代器超时

反向迭代器也支持超时控制：

```python
import plyvel
import time

db = plyvel.DB('./mydb', create_if_missing=True)

# 插入数据
for i in range(1000):
    db.put(f'key_{i:04d}'.encode(), f'value_{i}'.encode())

# 反向迭代器超时
try:
    iterator = db.iterator(reverse=True, timeout=0.5)
    for key, value in iterator:
        time.sleep(0.001)
        print(f"反向迭代: {key.decode()}")
except plyvel.IteratorTimeoutError:
    print(f"反向迭代器超时！已处理 {iterator.iterated_count()} 条记录")

iterator.close()
db.close()
```

## 异常处理

### 新的异常类型

- `IteratorTimeoutError`: 当迭代操作超时时引发

### 其他可能的异常

- `IteratorInvalidError`: 当迭代器无效时引发
- `IOError`: 当发生 IO 错误时引发
- `CorruptionError`: 当数据损坏时引发
- `RuntimeError`: 其他运行时错误

### 异常处理示例

```python
import plyvel
import time

db = plyvel.DB('./mydb', create_if_missing=True)

# 插入一些数据
for i in range(100):
    db.put(f'key_{i}'.encode(), f'value_{i}'.encode())

iterator = db.iterator(timeout=1.0)

try:
    for key, value in iterator:
        # 模拟可能的异常情况
        if int(key.decode().split('_')[1]) == 50:
            raise ValueError("模拟错误")
        time.sleep(0.01)
        
except plyvel.IteratorTimeoutError:
    print(f"迭代超时！已处理 {iterator.iterated_count()} 条记录")
except plyvel.IteratorInvalidError:
    print("迭代器无效！")
except Exception as e:
    print(f"发生其他错误: {e}")
finally:
    print(f"最终状态 - 已处理: {iterator.iterated_count()}, 耗时: {iterator.elapsed_time():.2f} 秒")
    iterator.close()
    db.close()
```

## 最佳实践

1. **合理设置超时时间**：根据您的数据集大小和处理速度设置合理的超时时间
2. **始终使用 try-finally**：确保在任何情况下都关闭迭代器和数据库
3. **监控迭代状态**：定期检查迭代器状态，及时发现问题
4. **处理超时异常**：不要忽略超时异常，应该根据业务逻辑进行适当处理
5. **资源清理**：在超时或异常发生后，确保所有资源都被正确释放

## 注意事项

- 超时控制使用线程机制实现，在 Windows 和 Unix 系统上都能正常工作
- 超时检查在每次迭代操作（next/prev）时进行
- 迭代器在超时或异常后仍然可以获取状态信息，但不能继续迭代
- 超时时间设置为 `None` 或不设置时，迭代器将不会超时（保持向后兼容）

## 性能影响

超时控制功能对性能的影响非常小，主要是在每次迭代操作时增加了时间检查。对于大多数应用场景，这种影响可以忽略不计。

## 总结

Plyvel 的迭代器超时控制和异常处理机制为您提供了更强大的工具来处理大量数据和复杂操作。通过合理使用这些功能，您可以提高应用程序的健壮性和可靠性，避免因长时间阻塞或异常导致的问题。