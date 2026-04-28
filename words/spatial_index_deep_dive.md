# `spatial_index.cuh` 精读版：顺着源码逐函数逐段落读

本文面向正在直接阅读 [`RTSpatial/include/rtspatial/spatial_index.cuh`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh>) 的读者，目标不是简单复述注释，而是说明：

1. 这份文件在 RTSpatial 里扮演什么角色
2. 每个函数在“输入 -> 状态变化 -> 输出”上做了什么
3. 它为什么要这样设计
4. 哪些地方体现了论文中的思想
5. 哪些地方是工程折中或当前局限

---

## 1. 先建立整体认识

### 1.1 这份文件是什么

`spatial_index.cuh` 是 RTSpatial 的核心头文件。它定义了一个模板类：

```cpp
template <typename COORD_T, int N_DIMS>
class SpatialIndex
```

这个类不是单纯的“几何对象容器”，也不是单纯的“查询函数集合”，而是一个完整的 **RT Core 空间索引调度器**。

它要同时管理：

- 主机端配置
- 设备端几何数组
- 设备端 OptiX AABB 数组
- 底层 GAS（Geometry Acceleration Structure）
- 顶层 IAS（Instance Acceleration Structure）
- 构建/更新所用的可复用显存池
- 相交查询的并行度预测

可以把它理解成：

> “把空间对象维护成 RT Core 能遍历的结构，并提供统一插入、删除、更新、查询接口的核心类。”

### 1.2 它依赖哪些下层模块

本文件最重要的依赖包括：

- [`rt_engine.h`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/details/rt_engine.h>)  
  负责真正的 OptiX module / pipeline / SBT / accel build / render
- [`envelope.cuh`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/geom/envelope.cuh>)  
  负责几何谓词和 `Envelope -> OptixAabb` 的转换
- [`launch_parameters.h`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/details/launch_parameters.h>)  
  规定 shader 能看到的输入
- [`sampler.h`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/details/sampler.h>)  
  支持相交查询的并行度估计
- [`queue.h`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/utils/queue.h>)  
  支持查询命中结果写回

所以 `spatial_index.cuh` 的位置大致是：

```text
用户调用
  -> SpatialIndex
    -> rt_engine / geometry / sampler / queue
      -> OptiX + CUDA + RT Core
```

---

## 2. 文件结构：怎么顺着读最舒服

如果按照源码顺序读，可以分成这 7 块：

1. 头文件依赖与 `Config` 定义，见第 1~37 行
2. 内部 kernel `CalculateNumIntersects`，见第 39~57 行
3. `SpatialIndex` 类开头与类型别名，见第 61~70 行
4. 生命周期管理：`Init` / `Clear` / `Insert` / `Delete` / `Update`
5. 三类查询入口：点、盒、线段
6. 调试与优化：`IntersectsWhatQueryProfiling`、`CalculateBestParallelism`、`Optimize`
7. private 状态：所有真实持久化的数据结构

建议读法：

1. 先读 `Config`
2. 再读 private 成员，看这个类“手上有哪些状态”
3. 回头读 `Init -> Insert -> Query`
4. 最后再读 `Delete/Update/Optimize/CalculateBestParallelism`

因为如果你不先知道它维护了哪些状态，很多函数看起来会像“杂乱的缓冲区操作”。

---

## 3. 第一部分：配置与内部 kernel

### 3.1 `Config`：所有行为开关的入口

见 [`spatial_index.cuh:22`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:22>)。

这份结构体大致分两组字段。

#### 第一组：索引容量与构建策略

```cpp
std::string ptx_root;
size_t max_geometries;
size_t max_queries;
bool preallocate;
bool prefer_fast_build_geom;
bool prefer_fast_build_query;
bool compact;
```

它们控制：

- PTX 在哪儿
- 最多预期多少几何和查询
- 是否提前 `reserve`
- 构建 BVH 时更偏向“构建快”还是“遍历快”
- 是否启用 OptiX compaction

这里最值得注意的是：

- `prefer_fast_build_geom` 和 `prefer_fast_build_query` 是分开的  
  说明作者把“几何索引构建”和“查询索引构建”视为两类不同开销
- `compact` 只对几何侧是长期收益，但对查询 BVH 通常没有必要，所以很多查询路径不会开 compaction

#### 第二组：并行度预测参数

```cpp
float geom_sample_rate;
float query_sample_rate;
float intersect_cost_weight;
uint32_t max_geom_samples;
uint32_t max_query_samples;
uint32_t max_parallelism;
```

这部分只服务于 **范围相交查询** 的 Ray Multicast 并行度预测，不影响普通点查询和 contains 查询。

它反映了一个重要事实：

> `SpatialIndex` 不只是“存数据并发查询”，它内部还嵌了一个性能模型。

### 3.2 `details::CalculateNumIntersects`

见 [`spatial_index.cuh:41`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:41>)。

这是一个内部 CUDA kernel，用于估计给定几何集合和查询集合之间的交点数量。

它的写法不是一线程处理一对，而是：

- 外层按 `warp` 分几何对象
- 内层按 `lane` 分查询对象

核心判断只有一句：

```cpp
if (geoms[geom_id].Intersects(queries[query_id])) {
  atomicAdd(n_intersects, 1);
}
```

所以这个 kernel 的功能非常纯粹：

> 用样本上的 brute-force 几何相交统计，估计整体 selectivity。

这是一种典型的“为了调参而做的小型原始统计 kernel”，不是正式算法路径。

---

## 4. 第二部分：类头与类型别名

见 [`spatial_index.cuh:61`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:61>)。

### 4.1 模板参数

```cpp
template <typename COORD_T, int N_DIMS>
class SpatialIndex
```

- `COORD_T`：坐标类型，通常是 `float` 或 `double`
- `N_DIMS`：维度，目前项目主链路主要跑 2D，点查询已补到 3D

### 4.2 `static_assert`

```cpp
static_assert(std::is_floating_point<COORD_T>::value,
              "Unsupported COORD_T type");
```

这说明当前库只支持浮点坐标，不支持整数网格坐标直接建索引。

### 4.3 类型别名

```cpp
using point_t = Point<COORD_T, N_DIMS>;
using envelope_t = Envelope<point_t>;
using line_t = Line<point_t>;
```

这三个别名非常重要，因为后面整份文件所有逻辑都围绕这三个类型展开。

---

## 5. 第三部分：生命周期管理

这部分是整份文件最重要的内容，决定了索引从“空对象”如何变成“可查询结构”。

## 5.1 `Init(const Config&)`

见 [`spatial_index.cuh:83`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:83>)。

### 5.1.1 逻辑分解

`Init()` 做了 6 件事：

1. 保存配置到 `config_`
2. 用 `ptx_root` 构造 `RTConfig`
3. 设置 `rt_config.n_pipelines = 10`
4. 初始化 `rt_engine_`
5. 估算显存池大小并初始化 `reuse_buf_`
6. 初始化采样器和样本缓冲区，最后调用 `Clear()`

### 5.1.2 为什么先建 `rt_engine_`

```cpp
details::RTConfig rt_config =
    details::get_default_rt_config(config.ptx_root);
rt_engine_.Init(rt_config);
```

这里说明 `SpatialIndex` 本身不直接创建 OptiX module/pipeline，而是把这件事完全交给 `RTEngine`。

也就是说：

- `SpatialIndex` 管理“空间索引语义”
- `RTEngine` 管理“OptiX 执行语义”

这是一种很清晰的职责分离。

### 5.1.3 显存池估算的意义

```cpp
auto buf_size = rt_engine_.EstimateMemoryUsageForAABB(...);
buf_size += rt_engine_.EstimateMemoryUsageForAABB(...);
buf_size *= 1.1;
buf_size += sizeof(OptixAabb) * config.max_queries;
reuse_buf_.Init(buf_size);
```

这里估算了两类空间：

- 几何 BVH 构建空间
- 查询 BVH 构建空间

再加一些冗余和查询 AABB 数组空间。

这说明作者的思路是：

> 与其每次查询时临时 `cudaMalloc`，不如预先准备一个可回收的大缓冲池。

这会显著减少高频查询中的动态显存分配成本。

### 5.1.4 `Clear()` 放在最后的意义

`Init()` 最后一行是：

```cpp
Clear();
```

也就是说，`Init()` 不是把索引直接置成“可查询状态”，而是置成：

> “运行时已经配置好，但当前没有任何几何数据”

这是一个很合理的初始化语义。

---

## 5.2 `Clear()`

见 [`spatial_index.cuh:118`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:118>)。

### 5.2.1 它清掉了什么

`Clear()` 依次清空：

- `reuse_buf_`
- `ias_handle_`
- `handle_to_as_buf_`
- `gas_handles_`
- `envelopes_`
- `h_prefix_sum_`
- `d_prefix_sum_`
- `touched_batch_ids_`
- `aabbs_`

并把主机前缀和重置成：

```cpp
h_prefix_sum_.push_back(0);
```

### 5.2.2 它不只是“清数组”

它的真正语义是：

> 清空“索引结构 + 几何数据 + 批次元数据 + 临时状态”。

所以 `Clear()` 更像“reset index state”，而不是普通容器清理。

---

## 5.3 `Insert(ArrayView<envelope_t>)`

见 [`spatial_index.cuh:142`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:142>)。

这是全文件最核心的一段代码。

### 5.3.1 高层逻辑

它做了三层事情：

1. 维护几何数组和 AABB 数组
2. 为“本次新增 batch”构建一个新的 GAS
3. 用所有 GAS 重建一个新的 IAS

### 5.3.2 先扩容再写入

```cpp
size_t prev_size = envelopes_.size();
envelopes_.resize(envelopes_.size() + envelopes.size());
aabbs_.resize(envelopes_.size());
```

注意这里：

- `prev_size` 记录旧数据结尾
- 之后所有写入都从 `prev_size` 开始

这意味着插入是 **append-only** 的，不会把旧批次重排。

### 5.3.3 envelope -> OptiX AABB

```cpp
thrust::transform(..., [] __device__(const envelope_t& envelope) {
  return details::EnvelopeToOptixAabb(envelope);
});
```

这一句是整个 RTSpatial 的桥梁：

> 用户语义下的几何包围盒，转换成 RT Core 可消费的 OptiX AABB。

如果你不理解 `EnvelopeToOptixAabb()`，就很难真正理解整个项目。

### 5.3.4 为什么先释放旧 IAS

```cpp
auto it_as_buf = handle_to_as_buf_.find(ias_handle_);
if (it_as_buf != handle_to_as_buf_.end()) {
  reuse_buf_.Release(it_as_buf->second.second);
  handle_to_as_buf_.erase(it_as_buf);
}
```

原因很简单：

- 插入了新的 GAS 之后，顶层 IAS 一定要重新组织
- 旧 IAS 已经过时
- 所以它占的缓冲区应先释放，留给新 IAS

### 5.3.5 为什么是“新增一批建一个 GAS”

```cpp
handle = rt_engine_.BuildAccelCustom(
    cuda_stream,
    ArrayView<OptixAabb>(
        thrust::raw_pointer_cast(aabbs_.data()) + prev_size,
        envelopes.size()),
    reuse_buf_, ...);
```

这里特别重要：构建 GAS 时只针对 `prev_size` 到末尾这一段 AABB。

这说明：

- 每次插入不是重建全量几何 BVH
- 而是给“新批次”单独建一个 GAS

这和论文里依赖 Instancing 支持动态插入的思路完全一致。

### 5.3.6 顶层 IAS 重建

```cpp
ias_handle_ = rt_engine_.BuildInstanceAccel(
    cuda_stream, gas_handles_, reuse_buf_, ...);
```

所有 GAS 都放进 `gas_handles_` 后，再统一建 IAS。

因此这个类的索引层次是：

```text
批次 1 -> GAS1
批次 2 -> GAS2
...
批次 n -> GASn
所有 GAS -> IAS
```

### 5.3.7 前缀和的作用

```cpp
h_prefix_sum_.push_back(h_prefix_sum_.back() + envelopes.size());
d_prefix_sum_ = h_prefix_sum_;
```

这表示：

- 第 `k` 个 batch 的结束位置记在前缀和里
- 后面 Delete/Update 可以通过对象全局 ID 反查它属于哪个 batch

所以 `prefix_sum` 实际上是：

> “全局对象编号 -> 所属 GAS 批次” 的索引表。

---

## 5.4 `Delete(ArrayView<size_t>)`

见 [`spatial_index.cuh:208`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:208>)。

### 5.4.1 删除的真实策略

这里没有真的把对象从 `envelopes_` 中移除，而是：

```cpp
envelope.Invalid();
v_aabbs[idx] = details::EnvelopeToOptixAabb(envelope);
```

也就是说：

- 把 envelope 退化成无效盒
- 再把对应 AABB 更新成无效形态

这是典型的“逻辑删除而非物理删除”。

### 5.4.2 如何找到受影响的 GAS

```cpp
auto it = thrust::upper_bound(..., idx);
auto batch_id = v_prefix_sum.end() - it - 1;
```

这段是全文件最巧的一部分之一。

它的作用是：

- 给定对象全局 ID `idx`
- 通过前缀和反推出它属于哪个 batch
- 再通过 `batch_id` 找到对应 `gas_handles_[batch_id]`

### 5.4.3 touched batch 位图

```cpp
v_touched_batch_ids.set_bit_atomic(batch_id);
```

因为一次删除可能删多个对象，其中多个对象可能属于同一个 batch。  
这里先用 bitset 记录“有哪些 batch 受影响”，最后再统一提取唯一 batch 列表。

这避免了重复更新同一个 GAS。

### 5.4.4 局部更新 GAS，最后更新 IAS

对于每个受影响 batch：

```cpp
rt_engine_.UpdateAccelCustom(...)
```

最后如果确实有 batch 被改动，再：

```cpp
rt_engine_.UpdateInstanceAccel(...)
```

所以 Delete 的完整策略是：

> 退化对象 -> 标记受影响 batch -> 局部 refit GAS -> 刷新 IAS

这是一个非常典型的“动态 BVH 工程折中方案”。

---

## 5.5 `Update(ArrayView<pair<size_t, envelope_t>>)`

见 [`spatial_index.cuh:280`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:280>)。

### 5.5.1 和 Delete 的相似性

它和 Delete 几乎同构，区别只是：

- Delete：把对象变 invalid
- Update：把对象替换成新 envelope

### 5.5.2 关键语义

```cpp
v_aabbs[idx] = details::EnvelopeToOptixAabb(envelope);
v_envelopes[idx] = envelope;
```

这说明：

- 几何真值存放在 `envelopes_`
- RT Core 实际使用的是 `aabbs_`

两者必须同步维护。

### 5.5.3 不变式

Update 结束后有一个隐含不变式：

> `envelopes_[i]` 与 `aabbs_[i]` 始终表示同一个几何对象的同一版本。

这是后面查询正确性的基本前提。

---

## 6. 第四部分：查询接口

这部分最能体现“host 侧只是组织参数，真正语义在 shader 里”。

## 6.1 点查询 `Query(point_t)`

见 [`spatial_index.cuh:352`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:352>)。

### 6.1.1 逻辑很短

它做的事只有：

1. 组装 `LaunchParamsContainsPoint`
2. 选择 shader module
3. 设定 launch 维度
4. `rt_engine_.Render()`

这说明点查询的复杂度几乎全部被藏进了 shader。

### 6.1.2 为什么分 `float/double` 和 `2D/3D`

你现在已经补过 3D 点查询，所以这里会根据：

- `COORD_T`
- `N_DIMS`

分发到不同 module：

- `MODULE_ID_FLOAT_CONTAINS_POINT_QUERY_2D`
- `MODULE_ID_DOUBLE_CONTAINS_POINT_QUERY_2D`
- `MODULE_ID_FLOAT_CONTAINS_POINT_QUERY_3D`
- `MODULE_ID_DOUBLE_CONTAINS_POINT_QUERY_3D`

所以这层是 **host 侧模块路由器**。

### 6.1.3 launch 维度

```cpp
dims.x = queries.size();
dims.y = 1;
dims.z = 1;
```

说明点查询的并行策略很简单：一维 launch，按 query 数量展开。

---

## 6.2 包围盒查询 `Query(envelope_t)`

见 [`spatial_index.cuh:421`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:421>)。

这一段分成两个完全不同的路径。

### 6.2.1 `Predicate::kContains`

contains 查询仍然很简单：

- 准备 `LaunchParamsContainsEnvelope`
- 选 contains-envelope shader
- 一维 launch

这说明“范围包含”在 host 侧没有额外复杂度，主要逻辑也放在 shader。

### 6.2.2 `Predicate::kIntersects`

这是全文件中最复杂的查询路径。

它完整实现了论文里的：

- Forward casting
- Query BVH construction
- Backward casting
- Ray Multicast parallelism

#### 步骤 1：Forward pass

```cpp
params.handle = ias_handle_;
rt_engine_.Render(cuda_stream, id, dims);
```

先拿当前几何 IAS 做一次前向查询。

#### 步骤 2：预测并行度

```cpp
int parallelism = CalculateBestParallelism(queries, cuda_stream);
```

这里会基于样本 selectivity 估计一个最佳 `k`。

#### 步骤 3：构建查询 AABB

```cpp
ArrayView<OptixAabb> aabbs_queries(...)
thrust::transform(... return details::EnvelopeToOptixAabb(queries[i], layer); )
```

这里很关键：查询对象本身也被编码成 OptiX AABB，并根据 `layer = i % parallelism` 打到不同 z-layer。

这就是代码层面的 Ray Multicast：  
**同一查询被复制到不同 layer/sub-space 上**。

#### 步骤 4：临时构建查询 BVH

```cpp
handle = rt_engine_.BuildAccelCustom(cuda_stream, aabbs_queries, ...);
```

说明相交查询不是只依赖几何索引，还要临时建“查询索引”。

#### 步骤 5：Backward pass

```cpp
params.handle = handle;
dims.x = params.geoms.size();
dims.y = parallelism;
rt_engine_.Render(...)
```

这一轮是从基础几何反向打到查询 BVH。

这里 `dims.y = parallelism` 就是把 Ray Multicast 真正反映到 launch 拓扑上。

#### 步骤 6：回滚缓冲区尾指针

```cpp
reuse_buf_.SetTail(curr_buf_size);
```

因为查询 BVH 只是临时结构，不该永久占用显存池。

这一步体现了 `reuse_buf_` 的“栈式临时对象管理”设计。

---

## 6.3 线段查询 `Query(line_t)`

见 [`spatial_index.cuh:531`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:531>)。

这里只有 `kIntersects` 路径，逻辑和点查询很像：

- 组装 `LaunchParamsIntersectsLine`
- 选 line shader
- 发 launch

说明这一路目前在 host 侧没有复杂调度。

---

## 7. 第五部分：调试与性能优化

## 7.1 `IntersectsWhatQueryProfiling`

见 [`spatial_index.cuh:580`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:580>)。

### 7.1.1 它是做什么的

这个函数不是正式 API，而是“把相交查询拆成几段单独计时”的 profiling 工具。

它测量三段：

- `Forward pass`
- `BVH build`
- `Backward pass`

### 7.1.2 为什么这样设计

因为相交查询的总时间来源很复杂：

- 正向 trace
- 查询 BVH 构建
- 反向 trace

如果不拆开，很难知道瓶颈到底在哪里。

### 7.1.3 结果读取方式

它不是直接从 host 侧知道结果数，而是把队列对象拿到 device 端，再用一个 `thrust::for_each` 把 `result.size()` 写到 pinned host 地址上。

这是一种很工程化的“轻量同步统计结果数”的写法。

---

## 7.2 `CalculateBestParallelism`

见 [`spatial_index.cuh:704`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:704>)。

这是最体现论文方法的一个函数。

### 7.2.1 输入输出

输入：

- 当前索引中的几何集合
- 本次范围相交查询集合

输出：

- 一个最优 `parallelism`（即 Ray Multicast 的 `k`）

### 7.2.2 步骤 1：采样

```cpp
geom_sample_size = ...
query_sample_size = ...
sampler_.Sample(...)
```

作者没有用全量 brute-force，而是对几何和查询分别采样，控制开销。

### 7.2.3 步骤 2：样本上估算 selectivity

```cpp
CalculateNumIntersects<<<...>>>(...)
predicated_n_intersects = sampled_n_intersects_ / geom_sample_rate / query_sample_rate
selectivity = predicated_n_intersects / (n_geoms * n_queries)
```

这里做的是：

- 样本交点数 -> 推回总体交点数
- 总体交点数 / 所有配对数 -> 得到 selectivity

### 7.2.4 步骤 3：枚举代价模型

```cpp
cast_rays_costs = n_geoms * parallelism * per_ray_search_costs;
intersect_costs = n_geoms * n_queries * selectivity / parallelism;
cost = (1 - w) * cast_rays_costs + w * intersect_costs;
```

这个模型很直观：

- `k` 大：ray 发射成本变大
- `k` 大：单条 ray 承担的相交工作量变小

最终通过权重 `intersect_cost_weight` 折中。

### 7.2.5 为什么只枚举 2 的幂

```cpp
parallelism *= 2;
```

说明作者默认认为 Ray Multicast 最自然的组织方式是 power-of-two，和 warp 执行更匹配。

---

## 7.3 `Optimize()`

见 [`spatial_index.cuh:780`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:780>)。

### 7.3.1 它要解决的问题

频繁插入之后，索引会出现很多小 GAS。  
小 GAS 太多会带来：

- 顶层 IAS 更复杂
- 缓冲区碎片更多
- 管理和更新成本上升

### 7.3.2 外层 `Optimize()`

外层函数：

1. 根据 `gas_handles_` 和 `h_prefix_sum_` 计算每个 GAS 大小
2. 设置一个 `merge_threshold`
3. 调递归版 `Optimize(gas_begin, gas_end, merge_threshold)`
4. 根据返回结果重建新的 `prefix_sum` 和 `gas_handles_`
5. 必要时重建某些合并分区对应的 GAS
6. 最后重建 IAS

### 7.3.3 递归版 `Optimize(begin,end,threshold)`

这部分像一个分治整理器：

- 0 个 GAS：返回空
- 1 个 GAS：直接保留
- 2 个 GAS：
  - 如果任意一个过小，就合并并返回 `handle=0`
  - 否则分别保留
- 多于 2 个：递归处理左右两半，再拼接结果

### 7.3.4 `handle == 0` 的含义

在外层 `Optimize()` 中：

```cpp
if (handle == 0) {
  handle = rt_engine_.BuildAccelCustom(...)
}
```

也就是说，递归函数不会直接在里面重建新 GAS，而是用 `handle=0` 这个哨兵值表示：

> “这一段需要在外层按合并后的 AABB 区间重新构建。”

这是很典型的“先做分区规划，再统一执行重建”的设计。

---

## 7.4 `PrintMemoryUsage()`

见 [`spatial_index.cuh:907`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:907>)。

它统计三部分：

- `reuse_buf_` 容量
- `envelopes_` 占用
- `aabbs_` 占用

然后打印总和。

这不是特别复杂，但对于大规模实验很有价值，因为：

- Ray Multicast 会带来临时查询 AABB
- 插入多个 batch 会带来多个 GAS
- 显存是 RTSpatial 的硬约束之一

---

## 8. 第六部分：private 成员到底怎么理解

见 [`spatial_index.cuh:919`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh:919>)。

这一段是读懂整份文件的关键。

### 8.1 运行时与配置

- `extra_stream_`：额外 CUDA stream
- `config_`：用户配置
- `rt_engine_`：OptiX 运行时封装

### 8.2 索引结构核心

- `reuse_buf_`：统一复用显存池
- `ias_handle_`：当前顶层 IAS
- `handle_to_as_buf_`：记录每个 handle 占了哪段缓冲区
- `gas_handles_`：所有底层 GAS

这四个成员一起构成了“RT Core 能查询的结构”。

### 8.3 几何数据核心

- `envelopes_`：真正的几何包围盒语义对象
- `aabbs_`：OptiX 使用的 AABB 表示
- `h_prefix_sum_ / d_prefix_sum_`：批次边界
- `touched_batch_ids_`：更新时标记受影响 batch

其中最核心的不变式是：

> `envelopes_[i]` 与 `aabbs_[i]` 必须始终表示同一个对象的同一个版本。

### 8.4 性能预测辅助

- `sampler_`
- `geom_samples_`
- `query_samples_`
- `sampled_n_intersects_`

这组成员完全服务于 `CalculateBestParallelism()`。

---

## 9. 把整份文件压缩成一条“主线”

如果只保留主线，可以这样理解：

1. `Init()`：建 OptiX 运行时 + 建显存池
2. `Insert()`：每个 batch 建一个 GAS，再把所有 GAS 组织成 IAS
3. `Query(point/envelope/line)`：根据查询类型选 shader，发起 OptiX launch
4. `Delete()/Update()`：找到受影响 batch，只 refit 那些 GAS，再更新 IAS
5. `CalculateBestParallelism()`：给范围相交查询选 Ray Multicast 的最佳 `k`
6. `Optimize()`：当 batch 太碎时，把小 GAS 合并整理

所以这份文件真正提供的是：

> 一个“支持动态批量维护、支持 RT Core 查询、支持相交查询调优”的空间索引框架。

---

## 10. 这份源码最值得你重点体会的 5 个设计点

### 10.1 用 IAS + 多个 GAS 代替“单棵大全量 BVH”

这是它支持动态插入/删除/更新的根本。

### 10.2 把 envelope 和 OptiX AABB 分开维护

这是“业务语义”和“RT Core 执行语义”分离的体现。

### 10.3 相交查询需要临时建“查询 BVH”

说明查询对象在这里也会被索引化，不只是基础几何索引化。

### 10.4 并行度预测不是拍脑袋，而是样本统计 + 代价模型

这直接把论文中的 Ray Multicast 思想落成了代码。

### 10.5 `reuse_buf_` 让所有构建和更新都像“在一块大工作区里切片”

这是很强的工程优化点，避免频繁显存分配释放。

---

## 11. 当前局限与阅读提醒

### 11.1 维度虽然模板化，但主功能仍偏 2D

尤其是：

- envelope 查询模块仍只分发 `_2D`
- line 查询也只接到了 `_2D`
- 3D 目前只补到了点查询链路

### 11.2 `Optimize()` 是启发式，不是理论最优

它能整理碎片，但不是严格全局最优分区。

### 11.3 `CalculateBestParallelism()` 假设比较强

它默认：

- 样本 selectivity 能代表整体
- ray search cost 可近似 `log10(n_queries)`
- `k` 取 2 的幂更好

这些都是合理工程近似，但不是严格数学结论。

---

## 12. 推荐你下一步怎么读

如果你已经读完这份文档，建议接着看：

1. [`rt_engine.h`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/details/rt_engine.h>)  
   理解 `BuildAccelCustom / BuildInstanceAccel / Render`
2. [`envelope.cuh`](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/geom/envelope.cuh>)  
   理解 `Contains / Intersects / EnvelopeToOptixAabb`
3. [`shaders_contains_point_query_2d.cu`](</e:/course/graduation_design/PPoPPAE/RTSpatial/src/shaders/shaders_contains_point_query_2d.cu>)  
   理解点查询如何通过 shader 真正执行
4. [`shaders_intersects_envelope_query_2d.cu`](</e:/course/graduation_design/PPoPPAE/RTSpatial/src/shaders/shaders_intersects_envelope_query_2d.cu>)  
   理解 Forward/Backward casting 如何落地

如果你愿意，我下一步可以继续写第二篇精读文档：

- **`rt_engine.h` 精读版**

这样你就能把 `SpatialIndex -> RTEngine -> Shader` 这条链彻底串起来。
