# 代码格式规范

## 命名规则

### 局部变量
小写 + 下划线命名法 (snake_case)

```python
point_count = 10
edge_list = []
```

### 成员变量
小写 + 下划线命名法，末尾添加下划线 `_` 以区别于局部变量

```python
class Sketch:
    def __init__(self):
        self._name_ = ""
        self._wire_ = None
        self._edges_ = []
```

### 全局变量
大写 + 下划线命名法 (UPPER_CASE)

```python
DEFAULT_TOLERANCE = 1e-6
MAX_RETRY_COUNT = 3
```

### 类名
大驼峰命名法 (PascalCase)

```python
class SketchBuilder:
    ...

class SweepPathGenerator:
    ...
```

### 函数名
小驼峰命名法 (camelCase)

```python
def buildWire():
    ...

def createFromPoints(point_list):
    ...
```
