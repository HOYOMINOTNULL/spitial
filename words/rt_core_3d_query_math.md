# 使用 RT Core 将点查询、范围包含查询、范围相交查询扩展到三维空间

## 1. 文档目的

本文说明如何把 `LibRTS / RTSpatial` 当前围绕二维矩形（rectangle / envelope）设计的三类查询：

1. 点查询（Point Query）
2. 范围包含查询（Range-Contains Query）
3. 范围相交查询（Range-Intersects Query）

扩展到三维轴对齐包围盒（Axis-Aligned Bounding Box, AABB）场景，并重点解释背后的数学原理。

这里讨论的“三维空间”默认指：

- 基础几何对象是三维轴对齐盒  
  $$B = [b_x^-, b_x^+] \times [b_y^-, b_y^+] \times [b_z^-, b_z^+]$$
- 查询对象可以是三维点、三维轴对齐盒，或为了 RT Core 执行而构造出的三维线段/射线
- RT Core 仍然负责 **BVH 遍历** 和 **射线与 AABB 的候选求交**
- 精确谓词判断仍可在 `IS shader` 或后处理阶段完成

---

## 2. 统一记号

### 2.1 三维点与三维盒

记三维点为

$$
p = (x, y, z)
$$

记三维轴对齐盒为

$$
B = [b_x^-, b_x^+] \times [b_y^-, b_y^+] \times [b_z^-, b_z^+]
$$

或写成最小角点与最大角点：

$$
B = (\mathbf{b}^{\min}, \mathbf{b}^{\max})
$$

其中

$$
\mathbf{b}^{\min} = (b_x^-, b_y^-, b_z^-), \qquad
\mathbf{b}^{\max} = (b_x^+, b_y^+, b_z^+)
$$

### 2.2 点包含谓词

点 $p$ 被盒 $B$ 包含，当且仅当

$$
b_x^- \le x \le b_x^+, \quad
b_y^- \le y \le b_y^+, \quad
b_z^- \le z \le b_z^+
$$

### 2.3 盒包含谓词

盒 $Q$ 被盒 $B$ 包含，当且仅当

$$
q_i^- \ge b_i^- \;\; \text{且} \;\; q_i^+ \le b_i^+,
\qquad i \in \{x,y,z\}
$$

### 2.4 盒相交谓词

盒 $B$ 与盒 $Q$ 相交，当且仅当三个坐标轴上的投影都重叠：

$$
q_i^- \le b_i^+ \;\; \text{且} \;\; q_i^+ \ge b_i^-,
\qquad i \in \{x,y,z\}
$$

这也是 `RTSpatial/include/rtspatial/geom/envelope.cuh` 中 `Contains` / `Intersects` 按维度循环判断的三维版本。

---

## 3. RT Core 中的三维射线与 AABB 求交

### 3.1 射线参数方程

三维射线写作

$$
r(t) = \mathbf{o} + t\mathbf{d}, \qquad t \ge 0
$$

其中：

- $\mathbf{o} = (o_x, o_y, o_z)$ 是射线原点
- $\mathbf{d} = (d_x, d_y, d_z)$ 是方向向量

若我们想用它表示有限线段，则把参数区间限制为

$$
t \in [t_{\min}, t_{\max}]
$$

常见做法：

- 点查询：$t_{\min}=0,\; t_{\max}=\varepsilon$
- 线段查询：$t_{\min}=0,\; t_{\max}=1$

### 3.2 三维 Slab 求交

设盒 $B$ 的三个维度分别形成三个 slab。对每个维度 $i \in \{x,y,z\}$：

若 $d_i \neq 0$，则

$$
t_i^- = \frac{b_i^- - o_i}{d_i}, \qquad
t_i^+ = \frac{b_i^+ - o_i}{d_i}
$$

若 $t_i^- > t_i^+$，则交换二者。

随后定义

$$
t_{\text{enter}} = \max(t_x^-, t_y^-, t_z^-), \qquad
t_{\text{exit}}  = \min(t_x^+, t_y^+, t_z^+)
$$

则射线与盒相交当且仅当

$$
t_{\text{enter}} \le t_{\text{exit}}
$$

并且与查询区间有交：

$$
[t_{\text{enter}}, t_{\text{exit}}] \cap [t_{\min}, t_{\max}] \neq \emptyset
$$

若某一维 $d_i = 0$，则要求

$$
o_i \in [b_i^-, b_i^+]
$$

否则该射线平行于该维的 slab 且不可能命中盒。

这正是二维 `RayParams<*,2>::HitAABB()` / `IsHit()` 在三维中的自然推广。

---

## 4. 三维点查询

## 4.1 数学目标

给定三维点集合 $S$ 和三维盒集合 $R$，点查询返回

$$
Q(R,S) = \{(B,p)\mid B\in R,\; p\in S,\; p \in B\}
$$

### 4.2 RT 建模

对每个三维点 $p=(x,y,z)$，构造一条极短射线：

$$
\mathbf{o} = p,\qquad \mathbf{d} = (1,1,1),\qquad t_{\min}=0,\qquad t_{\max}=\varepsilon
$$

其中 $\varepsilon$ 是很小的正数，例如单精度下可取接近 `FLT_MIN` 的数量级。

### 4.3 利用射线进行点查询的数学证明

下面给出更严格的证明。核心思想分成三步：

1. 证明：如果点在盒内，则“从该点出发的极短射线”一定命中盒；
2. 证明：如果点不在盒内，只要射线足够短，就不会命中盒；
3. 说明：在实际实现中，即便偶尔出现伪命中，只要最后再做一次精确包含判断，结果仍然严格正确。

#### 定理 4.1（盒内点的命中完备性）

设三维轴对齐盒

$$
B = [b_x^-, b_x^+] \times [b_y^-, b_y^+] \times [b_z^-, b_z^+]
$$

点

$$
p=(x,y,z)
$$

满足 $p\in B$。再设从点 $p$ 发出的射线段为

$$
r(t)=p+t\mathbf{d},\qquad t\in[0,\varepsilon]
$$

其中 $\mathbf{d}\neq \mathbf{0}$，$\varepsilon>0$。  
则该射线段与盒 $B$ 一定相交。

#### 证明

因为 $p\in B$，所以

$$
b_x^- \le x \le b_x^+,\qquad
b_y^- \le y \le b_y^+,\qquad
b_z^- \le z \le b_z^+
$$

按三维 slab 求交公式，对每个维度 $i\in\{x,y,z\}$，都有一个参数区间

$$
[t_i^-,t_i^+]
$$

表示射线在该坐标维上落入 slab 的全部参数范围。由于原点坐标 $o_i=p_i$ 本身已经落在区间 $[b_i^-,b_i^+]$ 内，所以必有

$$
0 \in [t_i^-,t_i^+], \qquad i\in\{x,y,z\}
$$

于是三个维度交集后的总有效参数区间

$$
[t_{\text{enter}}, t_{\text{exit}}]
=
[t_x^-,t_x^+] \cap [t_y^-,t_y^+] \cap [t_z^-,t_z^+]
$$

也必然满足

$$
t_{\text{enter}} \le 0 \le t_{\text{exit}}
$$

因此

$$
[t_{\text{enter}}, t_{\text{exit}}]\cap[0,\varepsilon]\neq\emptyset
$$

至少在 $t=0$ 处两者已有交集。故射线段 $r(t)$ 与盒 $B$ 相交。定理得证。

#### 推论 4.1

如果点 $p$ 在盒 $B$ 中，那么无论方向 $\mathbf d$ 取何值，只要 $\mathbf d \neq \mathbf 0$ 且 $\varepsilon>0$，从 $p$ 出发的短射线都可以作为该点的候选查询载体。

这说明“短射线模拟点”在数学上是**完备**的：  
真正的包含关系不会被漏掉。

---

#### 定理 4.2（盒外点的条件排除性）

设点 $p\notin B$。沿方向 $\mathbf d$ 考察射线

$$
r(t)=p+t\mathbf d,\qquad t\ge 0
$$

记该射线第一次进入盒 $B$ 的参数为

$$
t_* = \inf\{t\ge 0 \mid r(t)\in B\}
$$

若此集合为空，则记 $t_* = +\infty$。  
若取

$$
0<\varepsilon<t_*
$$

则有限射线段

$$
r(t),\qquad t\in[0,\varepsilon]
$$

与盒 $B$ 不相交。

#### 证明

由 $t_*$ 的定义可知，它是从点 $p$ 沿方向 $\mathbf d$ 前进时，射线首次进入盒 $B$ 的最小非负参数。若 $\varepsilon<t_*$，则对任意

$$
t\in[0,\varepsilon]
$$

都有

$$
t<t_*
$$

因此 $r(t)$ 尚未进入盒 $B$，即

$$
r(t)\notin B
$$

从而

$$
r([0,\varepsilon])\cap B = \emptyset
$$

定理得证。

#### 解释

定理 4.2 告诉我们：  
对盒外点，只要短射线的长度小于“到盒的首达距离”，它就不会产生候选命中。

不过在实际 RT Core 实现中，$t_*$ 通常事先未知，因此不能仅靠一个固定极小常数完全避免所有伪命中。也正因为如此，工程实现需要把“短射线命中”仅视为**候选条件**，而不是最终答案。

---

#### 定理 4.3（点查询结果的最终正确性）

设算法对每个点 $p$ 发射短射线，并得到候选集合

$$
C(p)=\{B\mid r_p([0,\varepsilon])\cap B\neq\emptyset\}
$$

随后再对每个候选盒执行精确包含判断：

$$
p \in B \iff
b_x^- \le x \le b_x^+ \;\wedge\;
b_y^- \le y \le b_y^+ \;\wedge\;
b_z^- \le z \le b_z^+
$$

记最终输出集合为

$$
F(p)=\{B\in C(p)\mid p\in B\}
$$

则

$$
F(p)=\{B\mid p\in B\}
$$

即算法最终输出与真实点查询结果完全一致。

#### 证明

先证明

$$
\{B\mid p\in B\}\subseteq F(p)
$$

若 $p\in B$，由定理 4.1 可知短射线一定命中盒 $B$，故 $B\in C(p)$；再由于 $p\in B$ 的精确谓词成立，故 $B\in F(p)$。

再证明

$$
F(p)\subseteq \{B\mid p\in B\}
$$

若 $B\in F(p)$，则按照 $F(p)$ 的定义，它必须同时满足：

1. $B\in C(p)$
2. $p\in B$

第二条已经直接给出 $B$ 是真实答案，因此 $B\in\{B\mid p\in B\}$。

两边互相包含，因此

$$
F(p)=\{B\mid p\in B\}
$$

定理得证。

#### 结论

这一定理非常重要。它表明：

- “短射线命中”只需要保证**不漏掉真答案**
- 即使它带来少量伪命中，也不会影响最终正确性
- 最终正确性由“候选完备性 + 精确谓词过滤”共同保证

### 4.4 从证明看 RT Core 点查询的本质

利用射线做点查询，本质上并不是说“点本身真的变成了几何上的线段”，而是说：

1. RT Core 擅长做的是 **BVH 遍历 + 射线/AABB 候选求交**
2. 点查询需要的是 **快速找到包含该点的候选盒**
3. 只要我们构造一种射线，使得

$$
p\in B \Rightarrow r_p([0,\varepsilon])\cap B\neq\emptyset
$$

就可以把点查询借壳为 RT Core 能加速的任务

因此，射线在这里承担的是一种 **查询编码（query encoding）** 的角色，而不是改变点查询本身的数学语义。

### 4.5 结论

三维点查询和二维点查询的本质完全一致：

- **BVH 负责候选筛选**
- **短射线模拟点**
- **精确包含谓词负责过滤伪命中**

从数学上看，它的正确性建立在以下链条上：

$$
\text{真实包含}
\Rightarrow
\text{候选命中}
\Rightarrow
\text{精确过滤保留}
$$

并且

$$
\text{伪命中}
\Rightarrow
\text{精确过滤删除}
$$

因此这是最容易扩展到三维的一类查询。

---

## 5. 三维范围包含查询

### 5.1 数学目标

给定基础盒集合 $R$ 与查询盒集合 $S$，返回

$$
Q_{\text{contains}}(R,S)=\{(B,Q)\mid B\in R,\; Q\in S,\; Q\subseteq B\}
$$

### 5.2 中心点化简

设查询盒

$$
Q = [q_x^-, q_x^+] \times [q_y^-, q_y^+] \times [q_z^-, q_z^+]
$$

其中心点为

$$
c_Q = \left(
\frac{q_x^-+q_x^+}{2},
\frac{q_y^-+q_y^+}{2},
\frac{q_z^-+q_z^+}{2}
\right)
$$

若 $Q \subseteq B$，则显然有

$$
c_Q \in B
$$

因此：

$$
Q \subseteq B \;\Rightarrow\; c_Q \in B
$$

这说明可以先把每个查询盒压缩成一个三维点 $c_Q$，通过“三维点查询”得到候选盒集合。

### 5.3 精确过滤

中心点在 $B$ 内部并不意味着 $Q$ 被 $B$ 完全包含，因此还必须做精确判断：

$$
Q \subseteq B
\iff
q_i^- \ge b_i^- \;\text{且}\; q_i^+ \le b_i^+,\quad i\in\{x,y,z\}
$$

### 5.4 结论

三维范围包含查询仍可沿用二维论文中的思路：

1. 查询盒 $\to$ 中心点
2. 用 RT Core 执行点查询拿到候选盒
3. 用三维盒包含谓词做精确过滤

其数学本质没有变化，只是从二维中心点

$$
\left(\frac{x^-+x^+}{2},\frac{y^-+y^+}{2}\right)
$$

扩展到了三维中心点。

---

## 6. 三维范围相交查询

这部分是三维扩展中最关键、也最容易出错的地方。

### 6.1 二维“对角线定理”不能直接照搬到三维

二维论文方法依赖如下事实：

> 对于两个二维轴对齐矩形，若它们相交，则至少可以通过“一个矩形的对角线”或“另一个矩形的反对角线”与对方矩形的相交来检测出来。

但在三维中，**固定数量的体对角线并不能像二维那样构成一个充分必要条件**。

#### 反例

设

$$
A = [0,1]\times[0,1]\times[0,1]
$$

$$
B = [-0.1,0.1]\times[0.45,0.55]\times[0.45,0.55]
$$

显然 $A$ 与 $B$ 相交，因为

$$
A\cap B = [0,0.1]\times[0.45,0.55]\times[0.45,0.55] \neq \emptyset
$$

但是 $A$ 的四条体对角线分别满足

$$
x=y=z,\quad x=y=1-z,\quad x=1-y=z,\quad x=1-y=1-z
$$

它们都不会经过盒 $B$ 这一块靠近面中心的小区域。

因此：

- 二维的“单对角线 / 反对角线”技巧 **不是** 三维中的严格等价推广；
- 三维必须换一种更稳妥的数学建模方式。

---

## 7. 三维范围相交的两个可行数学方案

## 7.1 方案 A：Minkowski 扩张 + 中心点判定

### 7.1.1 半边长表示

设盒 $B$ 的中心与半边长为

$$
c_B = \frac{\mathbf{b}^{\min}+\mathbf{b}^{\max}}{2},\qquad
h_B = \frac{\mathbf{b}^{\max}-\mathbf{b}^{\min}}{2}
$$

类似地，查询盒 $Q$ 的中心与半边长为 $c_Q,h_Q$。

### 7.1.2 相交条件

两个三维轴对齐盒相交当且仅当

$$
|c_{B,i}-c_{Q,i}| \le h_{B,i}+h_{Q,i},
\qquad i\in\{x,y,z\}
$$

这与区间重叠条件完全等价。

### 7.1.3 等价写法：查询中心落入膨胀盒

定义把基础盒 $B$ 按查询盒半边长 $h_Q$ 做轴向膨胀：

$$
B \oplus h_Q =
[b_x^- - h_{Q,x},\, b_x^+ + h_{Q,x}]
\times
[b_y^- - h_{Q,y},\, b_y^+ + h_{Q,y}]
\times
[b_z^- - h_{Q,z},\, b_z^+ + h_{Q,z}]
$$

则有

$$
B \cap Q \neq \emptyset
\iff
c_Q \in (B \oplus h_Q)
$$

### 7.1.4 数学优点

这是三维范围相交最整洁的数学表达，因为它把“盒相交”转化为“点包含”：

- 点：$c_Q$
- 被查询对象：按 $h_Q$ 膨胀后的盒

### 7.1.5 工程难点

问题在于 $h_Q$ 对每个查询都可能不同，因此：

- 不能只对基础几何构建一棵固定 BVH；
- 同一个基础盒对不同查询需要不同的“膨胀版本”。

因此方案 A **数学上最优雅**，但直接映射到静态 RT Core BVH 上并不如二维那样自然。

---

## 7.2 方案 B：中心点 + 12 条边线段的两阶段判定

这是更适合 RT Core 的三维严格方案。

### 7.2.1 三维盒的边和中心

一个三维轴对齐盒有：

- 8 个顶点
- 12 条边
- 1 个中心点

我们把每条边表示为有限线段

$$
e(t)=p_0+t(p_1-p_0),\qquad t\in[0,1]
$$

RT Core 中可把它看成一条有限射线。

### 7.2.2 相交判定定理

对于两个三维轴对齐盒 $A,Q$，若 $A\cap Q\neq\emptyset$，则至少满足以下四类事件之一：

1. $c_Q \in A$
2. $c_A \in Q$
3. $Q$ 的某条边与 $A$ 相交
4. $A$ 的某条边与 $Q$ 相交

#### 证明思路

- 如果 $Q$ 的中心在 $A$ 内，则交集非空；
- 如果 $A$ 的中心在 $Q$ 内，则交集非空；
- 如果两个中心都不在对方内部，但两个盒仍然相交，那么交集必然涉及边界穿越；
- 对于轴对齐凸盒，边界穿越最终会表现为“至少一条边线段进入对方盒内”。

这就把三维范围相交化成了：

- **点包含测试**
- **线段与 AABB 的求交测试**

而这两者都可以很好地映射到 RT Core。

### 7.2.3 线段与盒相交的数学判定

设线段

$$
e(t)=p_0+t\mathbf{d},\qquad t\in[0,1]
$$

其中

$$
\mathbf{d}=p_1-p_0
$$

则可直接套用三维 slab 公式。只要

$$
[t_{\text{enter}},t_{\text{exit}}]\cap[0,1]\neq\emptyset
$$

就说明边线段与盒相交。

### 7.2.4 RT Core 中的两阶段执行

#### 前向阶段（Forward Pass）

对每个查询盒 $Q$：

- 发射 1 个中心点短射线
- 发射 12 个边线段射线

并在基础盒 BVH 上搜索。

#### 反向阶段（Backward Pass）

为了检测“基础盒中心落在查询盒内部”以及“基础盒边穿入查询盒”的情况，可以像二维论文那样：

- 对查询盒批次构建临时 BVH
- 从基础盒中心和基础盒边发射反向查询

这样可以完整覆盖：

- 普通部分重叠
- 基础盒包含查询盒
- 查询盒包含基础盒

### 7.2.5 射线数量

若使用“中心 + 12 条边”的三维严格方案，则单个盒在一个方向上的查询代价大致是：

- 1 条中心短射线
- 12 条边线段射线

即每个盒约 13 条射线。若做前向 + 反向两遍，则总常数约为 26。

虽然常数大于二维的 2 条对角线方案，但它是 **严格成立** 的三维 RT 方案。

---

## 8. 三维实现时与当前 RTSpatial 代码的对应关系

从当前仓库看，数学抽象已经部分具备三维推广的基础，但实现层仍明显偏二维：

### 8.1 已经具备维度泛化趋势的部分

`Envelope<POINT_T>::Contains` 与 `Envelope<POINT_T>::Intersects` 已经采用

```cpp
for (int dim = 0; dim < n_dims; dim++)
```

按维度循环判断，因此谓词层的数学定义本身是容易扩展到三维的。

### 8.2 需要补齐的关键点

#### (1) 三维点类型

当前 `RTSpatial/include/rtspatial/geom/point.cuh` 只有：

- `Point<float, 2>`
- `Point<double, 2>`

若要支持三维，需要新增：

- `Point<float, 3>`
- `Point<double, 3>`

并提供 `get_z()`、`set_z()`、`get_coordinate(2)`。

#### (2) 三维 AABB 映射

当前 `EnvelopeToOptixAabb<*,2>` 把 `z` 固定为 0 或 layer：

```cpp
aabb.minZ = aabb.maxZ = 0;
```

三维版本必须改为：

$$
aabb.minZ = z^- , \qquad aabb.maxZ = z^+
$$

#### (3) 三维射线参数

当前 `RayParams<float,2>` / `RayParams<double,2>` 的 slab 测试只循环 2 维。

三维版本需要改成：

- `float3` / `double3`
- 循环 `i=0,1,2`
- 处理三维 `t_enter / t_exit`

#### (4) 有效性判断

当前 `Envelope::IsValid()` 仍写成

```cpp
return min_.get_x() < max_.get_x() && min_.get_y() < max_.get_y();
```

三维时需要改为三个维度同时有效：

$$
b_x^- < b_x^+ \;\wedge\;
b_y^- < b_y^+ \;\wedge\;
b_z^- < b_z^+
$$

#### (5) Shader 模块

当前仓库中的 shader 文件仍明显是 `_2d` 命名，例如：

- `shaders_contains_point_query_2d.cu`
- `shaders_contains_envelope_query_2d.cu`
- `shaders_intersects_envelope_query_2d.cu`

若扩展三维，需要新增：

- 点查询 3D shader
- contains envelope 3D shader
- intersects envelope 3D shader
- 若采用“边线段方案”，还需要三维 edge query shader

---

## 9. 推荐的三维扩展路线

若目标是“先做正确、再做快”，推荐顺序如下：

### 路线 1：先扩展点查询

- 最简单
- 数学与二维完全同构
- 可最快验证 `Point<*,3>`、`EnvelopeToOptixAabb<*,3>`、`RayParams<*,3>` 是否正确

### 路线 2：再扩展范围包含

- 仍然只需要“中心点 + 精确过滤”
- 可直接复用三维点查询

### 路线 3：最后扩展范围相交

这里不建议直接照搬二维对角线思路，而建议二选一：

#### 方案 3A：先实现 Minkowski 版原型

优点：

- 数学最整洁
- 公式短、证明直接

缺点：

- 查询相关的膨胀盒不适合直接复用静态 BVH

#### 方案 3B：实现“中心 + 12 边”的严格 RT 版

优点：

- 与 RT Core 的“线段 / 射线 + AABB”工作流更契合
- 可以严格覆盖三维盒相交

缺点：

- 常数开销较大
- shader 与查询组织更复杂

若要与当前 `LibRTS / RTSpatial` 的工程结构保持一致，**更推荐方案 3B**。

---

## 10. 总结

把三类查询扩展到三维空间时，可以概括为：

### 点查询

- 数学上直接从二维升维到三维
- 仍使用“短射线模拟点”

### 范围包含查询

- 仍使用“查询盒中心点化简 + 三维精确包含过滤”

### 范围相交查询

- 二维的“单对角线 / 反对角线”技巧不能直接照搬
- 更稳妥的三维方法有两类：
  1. **Minkowski 扩张 + 中心点判定**
  2. **中心点 + 12 条边线段的两阶段 RT 判定**

如果从 RT Core 的实现可行性出发，三维范围相交最推荐的数学路线是：

> 用三维中心点处理“包含型相交”，用 12 条边线段处理“边界穿越型相交”，并通过前向 / 反向两阶段完成严格覆盖。

---

## 11. 与本文档直接相关的仓库文件

- `RTSpatial/include/rtspatial/geom/envelope.cuh`
- `RTSpatial/include/rtspatial/geom/point.cuh`
- `RTSpatial/include/rtspatial/details/ray_params.h`
- `RTSpatial/include/rtspatial/spatial_index.cuh`
- `RTSpatial/src/shaders/shaders_contains_point_query_2d.cu`
- `RTSpatial/src/shaders/shaders_contains_envelope_query_2d.cu`
- `RTSpatial/src/shaders/shaders_intersects_envelope_query_2d.cu`

---

## 12. 一句话结论

三维点查询和三维范围包含查询几乎可以直接继承二维方法；真正需要重新设计的是三维范围相交查询，而其最稳妥的数学方案不是“固定几条三维对角线”，而是“中心点 + 边线段 + 两阶段 RT 判定”。
