# PPoPPAE 项目结构与主要文件功能说明

## 1. 阅读说明

这份文档按“从外到内”的顺序介绍项目结构：

1. 顶层脚本和配置
2. `expr` 实验脚本
3. `RTSpatial` 核心库
4. `SpatialQueryBenchmark` 基准测试框架
5. `RayJoin` 对比项目
6. `words` 论文与辅助材料

说明原则：

- 对**核心代码和核心脚本**尽量逐文件说明。
- 对**第三方依赖目录**按组件说明，不逐个 vendor 文件展开。
- 对**自动生成文件**只说明用途，不展开内部实现。

---

## 2. 顶层目录与文件

### 顶层目录

- `.git/`：Git 版本库元数据。
- `.venv/`：当前本地 Python 虚拟环境，主要给论文处理脚本和辅助工具使用。
- `expr/`：项目级实验脚本、日志、绘图脚本和数据生成脚本。
- `RayJoin/`：用于对比的 RT Core 空间连接/PIP 项目。
- `RTSpatial/`：本项目最核心的 RT Core 空间索引库。
- `SpatialQueryBenchmark/`：统一 benchmark 框架，负责调用 RTSpatial、LBVH、Boost、CGAL、ParGeo、GLIN 等基线。
- `words/`：论文、PDF、插图和说明文档相关文件。

### 顶层普通文件

- `.DS_Store`：macOS 目录元数据，无业务含义。
- `.gitignore`：Git 忽略规则。
- `.gitmodules`：Git 子模块配置。
- `0_check_env.sh`：检查 `wget/cmake/conda` 等环境依赖是否存在。
- `1_install_deps.sh`：下载并安装 `gflags/glog/geos/CGAL/Boost/OptiX/RTSpatial/cuspatial/python` 环境。
- `2_build_benchmarks.sh`：编译 `SpatialQueryBenchmark` 和 `RayJoin`。
- `3_download_datasets.sh`：下载真实数据集、查询集和合成数据集。
- `4_run_experiments.sh`：运行 benchmark，生成原始日志。
- `5_draw_figures.sh`：从日志生成论文图表 PDF。
- `common.sh`：全局路径和总开关定义，如 `AE_HOME/AE_DEPS_DIR/AE_RUN_GPU`。
- `download_dataset.py`：从 OneDrive/分享链接下载数据集压缩包。
- `NVIDIA-OptiX-SDK-8.0.0-linux64-x86_64.sh`：本地放置的 OptiX SDK 安装脚本。
- `README.md`：整个 artifact 的总说明，告诉你怎样复现实验。
- `requirements.txt`：Python 依赖列表，主要给绘图和数据处理脚本使用。
- `runme.sh`：总入口脚本，顺序执行 `0~5`。

---

## 3. `expr/`：项目级实验脚本

### `expr/` 顶层

- `common.sh`：定义数据集文件名、查询规模、batch size、selectivity 等实验常量。

### `expr/dataset/`

- `generator.py`：生成查询或合成空间对象的 Python 逻辑。
- `gen_query.sh`：批量生成真实数据集对应的点查询、范围包含查询、范围相交查询。
- `gen_synthetic.sh`：批量生成合成数据集及其查询。
- `tiger2wkt.py`：把 TIGER 等原始数据转换成 WKT。

### `expr/query/`

- `query.sh`：主查询实验脚本，跑 point/range contains/range intersects 以及并行度调优实验。
- `scalability.sh`：跑 RTSpatial 在合成数据上的可扩展性实验。
- `update.sh`：跑插入、删除、更新比例敏感性实验。
- `pip.sh`：跑 PIP 实验，对比 RTSpatial、cuSpatial、RayJoin。
- `cuspatial_point_contains.py`：用 cuSpatial 跑点查询。
- `cuspatial_pip.py`：用 cuSpatial 跑点在多边形查询。
- `paper_logs.zip`：论文公开日志的压缩包。
- `paper_logs/`：解压后的公开日志目录，用于重绘论文图。
- `paper_logs/logs/`：所有公开实验日志。
- `paper_logs/__MACOSX/`：压缩包附带的 macOS 元数据，可忽略。

### `expr/draw/`

- `common.py`：绘图时统一使用的数据集标签、hatch、marker、linestyle。
- `draw_query.py`：画点查询、范围包含、范围相交、Ray Multicast 图。
- `draw_scalability.py`：画可扩展性图。
- `draw_update.py`：画索引构建/更新吞吐/更新敏感性图。
- `draw_pip.py`：画 PIP 对比图。
- `__pycache__/`：Python 缓存目录。

---

## 4. `RTSpatial/`：核心 RT Core 空间索引库

### `RTSpatial/` 顶层

- `.clang-format`：代码格式化规则。
- `.gitignore`：忽略规则。
- `CMakeLists.txt`：RTSpatial 顶层构建脚本，负责编译 shader PTX 和安装头文件。
- `README.md`：RTSpatial 自身说明，强调它是 Fast Spatial Indexing Library。
- `rtspatial-config.in.cmake`：供下游 `find_package(rtspatial)` 使用的 CMake 配置模板。
- `rtspatial-config-version.in.cmake`：版本配置模板。

### `RTSpatial/.github/`

- `workflows/ci.yml`：CI 配置。

### `RTSpatial/cmake/`

- `configure_build_type.cmake`：构建类型设置。
- `FindOptiX.cmake`：查找 OptiX SDK。
- `nvcuda_compile_module.cmake`：把 `.cu` shader 编译成 PTX 模块。

### `RTSpatial/dataset/`

- `generator.py`：生成 RTSpatial 示例/测试数据。
- `gen_data.sh`：调用生成脚本。
- `box/`：示例包围盒数据。
- `point/`：示例点数据。
- `box/gaussian_1000.wkt`：高斯分布盒数据。
- `box/uniform_1000.wkt`：均匀分布盒数据。
- `point/gaussian_1000.wkt`：高斯分布点数据。
- `point/uniform_1000.wkt`：均匀分布点数据。

### `RTSpatial/examples/`

- `CMakeLists.txt`：示例构建脚本。
- `flags.cpp` / `flags.h`：示例程序命令行参数。
- `spatial_index.cu`：RTSpatial 示例程序，演示如何加载数据、建索引、做查询。
- `wkt_loader.h`：示例中的 WKT 读取辅助。
- `cmake/FindGFlags.cmake`：示例程序查找 gflags 的 CMake 文件。

### `RTSpatial/expr/`

- `run_synthetic.sh`：RTSpatial 自身的小型合成实验脚本。

### `RTSpatial/include/rtspatial/`

- `rtspatial.h`：总入口头文件，给外部项目统一 include。
- `spatial_index.cuh`：核心类 `SpatialIndex`，实现建索引、查询、更新、优化、内存统计。
- `spatial_index.annotated.md`：对 `spatial_index.cuh` 的逐行中文讲解。

#### `default_handlers/`

- `collecting_handlers.h`：默认收集型 handler，把 `(geom_id, query_id)` 命中对写入队列。
- `counting_handlers.h`：默认计数型 handler，只统计命中次数。

#### `details/`

- `config.h`：内部基础配置/宏。
- `launch_parameters.h`：OptiX launch params 结构体定义。
- `ray_params.h`：射线参数和 slab 相交辅助，当前主要实现了二维。
- `reusable_buffer.h`：可复用 GPU 缓冲区，用于 BVH 构建和更新。
- `rt_engine.h`：RTSpatial 最底层的 OptiX 封装，负责 module、pipeline、SBT、accel build、render。
- `sampler.h`：采样器，用于并行度预测时做采样估计。
- `sbt_record.h`：OptiX Shader Binding Table 记录结构。

#### `geom/`

- `envelope.cuh`：轴对齐包围盒 `Envelope` 定义，包含 `Contains/Intersects/EnvelopeToOptixAabb`。
- `line.cuh`：线段类型。
- `point.cuh`：点类型，当前已补到 `Point<*,3>`。
- `predicates.h`：几何谓词枚举，如 `kContains/kIntersects`。

#### `utils/`

- `array_view.h`：轻量设备数组视图。
- `bitset.h`：设备端 bitset。
- `exception.h`：异常和 OptiX/CUDA 检查辅助。
- `helpers.h`：杂项辅助函数。
- `queue.h`：设备端队列。
- `shared_value.h`：主机/设备共享单值封装。
- `stopwatch.h`：计时器。
- `stream.h`：CUDA stream 封装。
- `type_traits.h`：CUDA 向量类型映射，如 `float2/float3`。
- `util.h`：核心宏和设备/主机工具函数。

### `RTSpatial/src/`

- `CMakeLists.txt`：安装 shaders 目录和库头文件。

#### `RTSpatial/src/shaders/`

- `shaders_contains_point_query_2d.cu`：二维点查询 shader。
- `shaders_contains_point_query_3d.cu`：新增的三维点查询 shader。
- `shaders_contains_envelope_query_2d.cu`：二维范围包含查询 shader。
- `shaders_intersects_envelope_query_2d.cu`：二维范围相交查询 shader。
- `shaders_intersects_line_query_2d.cu`：二维线段相交查询 shader。

### `RTSpatial/test/`

- `CMakeLists.txt`：测试构建入口。
- `rtspatial_tests.cu`：测试主入口。
- `test_commons.h`：测试公共辅助。
- `test_point_queries.h`：点查询测试。
- `test_envelope_queries.h`：包围盒查询测试。
- `test_line_queries.h`：线段查询测试。

### `RTSpatial/misc/`

- `shp2wkt.py`：把 shp 转成 WKT。

---

## 5. `SpatialQueryBenchmark/`：统一基准测试框架

### 顶层

- `.gitignore`：忽略规则。
- `.gitmodules`：子模块配置。
- `CMakeLists.txt`：benchmark 构建脚本；会链接 RTSpatial，并编译查询/PTX。
- `README.md`：该 benchmark 的局部说明。

### `cmake/`

- `configure_build_type.cmake`：构建类型设置。
- `FindGFlags.cmake`：查找 gflags。
- `FindRTSpatial.cmake`：查找安装好的 RTSpatial。

### `expr/`

这套脚本基本是顶层 `expr/` 的镜像版，用于在 benchmark 子目录内部单独复现实验。

- `common.sh`：实验参数常量。
- `dataset/`：查询/合成数据生成。
- `query/`：跑实验。
- `draw/`：从日志画图。
- `.DS_Store`：无业务含义。

### `src/` 顶层

- `benchmark_configs.h`：把命令行参数解析成 `BenchmarkConfig`。
- `config.h`：项目级宏或配置。
- `flags.cpp` / `flags.h`：gflags 命令行参数定义。
- `geom_common.h`：统一的 benchmark 几何类型别名。
- `stopwatch.h`：计时工具。
- `time_stat.h`：统一的时间统计结构体。
- `wkt_loader.h`：读取 WKT 文件。

### `src/gen/`

- `gen.cpp`：生成查询集/合成查询的主程序。
- `generator.h`：生成点查询、范围包含、范围相交查询的具体逻辑。

### `src/query/`

- `query.cpp`：主 benchmark 入口，按 `query_type/index_type` 分发到不同实现。
- `pip.cpp`：PIP benchmark 入口。

#### `query/boost/`

- `point_query.h`：Boost R-Tree 点查询实现。
- `range_query.h`：Boost R-Tree 范围查询实现。
- `update.h`：Boost 相关更新测试实现。

#### `query/cgal/`

- `point_query.h`：CGAL 点查询实现。

#### `query/glin/`

- `range_query.h`：GLIN 范围查询实现。

#### `query/lbvh/`

- `point_query.cu` / `point_query.h`：LBVH 点查询实现。
- `range_query.cu` / `range_query.h`：LBVH 范围查询实现。

#### `query/pargeo/`

- `point_query.h`：ParGeo 点查询实现。

#### `query/rtspatial/`

- `common.h`：把 benchmark 几何类型转换成 RTSpatial 类型的辅助函数。
- `point_query.cu` / `point_query.h`：RTSpatial 点查询 benchmark 封装。
- `range_query.cu` / `range_query.h`：RTSpatial 范围查询 benchmark 封装。
- `update.cu` / `update.h`：RTSpatial 插入、删除、更新 benchmark 封装。
- `pip_query.cu` / `pip_query.h`：RTSpatial PIP benchmark 封装。
- `pip_context.h`：PIP 的上下文结构。
- `pip_handler.h`：PIP 专用 handler。

### `thirdparty/`

这里只说明组件，不逐个 vendor 文件展开：

- `GLIN/`：学习型复杂几何索引基线。
- `lbvh/`：GPU 线性 BVH 基线实现。
- `ParGeo/`：并行计算几何基线。

这些第三方目录里的 `README/CMakeLists/src/include/test` 等文件，分别服务于其自身的构建、算法实现与测试，不是本项目作者手写核心逻辑。

---

## 6. `RayJoin/`：对比项目

`RayJoin` 主要用于 PIP 和空间连接的 RT Core 对比实验。

### 顶层

- `.clang-format`：格式化规则。
- `.gitignore`：忽略规则。
- `CMakeLists.txt`：主构建脚本。
- `LICENSE`：许可证。
- `README.md`：项目说明。

### `.github/`

- `workflows/ci.yml`：CI 配置。

### `cmake/`

- `configure_build_type.cmake`：构建类型配置。
- `FindGFlags.cmake` / `FindGlog.cmake` / `FindOptiX.cmake`：依赖查找。
- `nvcuda_compile_module.cmake`：编译 CUDA/OptiX 模块。

### `deps/lbvh/`

- `lbvh.cuh`、`lbvh/`、`README.md`、`Makefile` 等：RayJoin 内部自带的 LBVH 依赖。

### `expr/`

- `env.sh`：实验环境变量。
- `run_ag.sh`：Adaptive Grouping 实验。
- `run_microbenchmark.sh`：微基准测试。
- `run_overlay.sh`：overlay 实验。
- `run_query.sh`：查询实验。
- `run_scalability.sh`：可扩展性实验。
- `overlay-expr.xlsx`：实验表格。
- `draw/`：大量论文图、CSV、绘图脚本和结果文件。

### `misc/`

- `cdb2shp.py` / `shp2cdb.py`：CDB 与 shp 互转。
- `generator.py`：辅助生成器。
- `gen_points_rasterjoin.py` / `shp2rasterinterval.py` / `shp2rasterjoin_polygon.py`：为其他对比方案准备数据。
- `gen_polys.sh`：生成多边形数据。
- `shp2wkt.py` / `wkt2shp.py`：WKT 与 shp 互转。
- `tiger2shapefile.py` / `tiger_sample_points.py`：TIGER 数据转换或采样。
- `test.py`：小测试脚本。

### `src/` 顶层

- `CMakeLists.txt`：源码构建入口。
- `config.h`：项目配置。
- `context.h`：上下文定义。
- `flags.cc` / `flags.h`：命令行参数。
- `overlay.cc`：overlay 程序入口。
- `query.cc`：query 程序入口。
- `run_overlay.cu` / `run_overlay.cuh`：overlay 实验实现。
- `run_query.cu` / `run_query.cuh`：查询实验实现。

#### `src/algo/`

- `launch_parameters.h`：OptiX launch 参数。
- `lsi.h`：线段相交算法接口。
- `pip.h`：点在多边形算法接口。
- `rt_lsi_custom.cu`：RT Core 版 LSI shader。
- `rt_pip_custom.cu`：RT Core 版 PIP shader。

#### `src/app/`

- `lsi.h` / `pip.h`：LSI、PIP 抽象基类。
- `lsi_grid.h` / `pip_grid.h`：grid 版实现。
- `lsi_lbvh.h` / `pip_lbvh.h`：LBVH 版实现。
- `lsi_rt.h` / `pip_rt.h`：RT Core 版实现。
- `map_overlay*.h`：overlay 应用层封装，分别对应 grid / lbvh / rt 版本。
- `output_chain.h`：结果输出或后处理链。
- `overlay_config.h`：overlay 配置。
- `query_config.h`：查询配置。

#### `src/grid/`

- `cell.h`：网格单元。
- `uniform_grid.h`：均匀网格结构。

#### `src/map/`

- `bounding_box.h`：边界盒。
- `map.h`：地图/多边形容器。
- `planar_graph.h`：平面图表示。
- `polygon_parser.h`：多边形解析。
- `scaling.h`：缩放规则。

#### `src/rt/`

- `primitive.h`：RT primitive 定义。
- `rt_engine.cu` / `rt_engine.h`：RayJoin 的 OptiX 运行时封装。
- `sbt_record.h`：SBT 记录。

#### `src/tree/`

- `primtive.h`：与树结构/BVH primitive 相关的辅助。

#### `src/util/`

- `array_view.h`、`bitset.h`、`queue.h`、`shared_value.h`、`stream.h`、`stopwatch.h` 等：和 RTSpatial 类似的基础工具层。
- `exception.h`：错误检查。
- `helpers.h` / `util.h`：杂项辅助。
- `helper_mortonCode.h`：Morton 编码相关工具。
- `int128.h` / `int128_intrinsics.h` / `xmp.h`：高精度整数支持。
- `launcher.h`：kernel 启动辅助。
- `markers.h`：标记/常量。
- `rational.h`：有理数表示。
- `shared_array.h`：共享数组封装。
- `timer.h`：计时器。
- `type_traits.h`：类型 traits。
- `vec_math.h`：向量数学。

### `test/`

- `test_overlay.sh`：overlay 测试脚本。
- `dataset/`：测试数据文件。

---

## 7. `words/`：论文与辅助材料

### 目录

- `skills/`：和论文写作相关的 skill。
- `figures/`：从 PDF 裁出的旧版图。
- `page_previews/`：PDF 页面预览图。
- `redrawn_figures/`：重新绘制的论文插图和图表。

### 文档与论文文件

- `期刊论文.pdf`：核心参考论文 PDF。
- `期刊论文_extracted.txt`：从 PDF 提取的文本。
- `毕业设计.docx`：原始学校模板或已有文档。
- `本科毕业论文_草稿.md`：论文正文草稿 Markdown。
- `本科毕业论文_草稿.docx`：最初的 Word 草稿。
- `本科毕业论文_草稿_纯文字备份.docx`：纯文字版备份。
- `本科毕业论文_草稿_插图版.docx`：使用 PDF 裁图的版本。
- `本科毕业论文_草稿_自绘插图版.docx`：使用重绘图片的版本。
- `本科毕业论文_草稿_自绘插图表格版.docx`：目前最完整的插图+表格版。
- `thesis_with_figures.docx`：英文文件名的裁图版。
- `thesis_with_redrawn_figures.docx`：英文文件名的自绘插图版。
- `thesis_with_redrawn_figures_and_tables.docx`：英文文件名的自绘插图表格版。
- `rt_core_3d_query_math.md`：关于 3D RT Core 点查询/范围查询数学原理的说明文档。

### 论文处理脚本

- `generate_thesis_docx.py`：把 Markdown 草稿转成基础 docx。
- `extract_paper_figures.py`：从论文 PDF 裁图。
- `render_page_previews.py`：把 PDF 页面渲染成预览图。
- `insert_images_into_thesis.py`：把旧版插图插入论文 docx。
- `generate_redrawn_figures.py`：根据论文内容和公开日志重绘图。
- `build_redrawn_docx.py`：把自绘图插入论文 docx。
- `add_tables_to_redrawn_docx.py`：把必要表格插入论文 docx。

### `words/figures/`

- `fig2_bvh_instancing.png`：BVH/Instancing 旧版裁图。
- `fig3_point_query.png`：点查询旧版裁图。
- `fig4_range_intersects.png`：范围相交旧版裁图。
- `fig5_ray_multicast.png`：Ray Multicast 旧版裁图。
- `fig6_point_perf.png`：点查询性能旧版裁图。
- `fig8_range_intersects_perf.png`：范围相交性能旧版裁图。
- `fig9_load_balance_perf.png`：并行度效果旧版裁图。
- `fig10_update_perf.png`：更新性能旧版裁图。
- `fig12_pip_perf.png`：PIP 旧版裁图。

### `words/page_previews/`

- `page_5.png` / `page_6.png` / `page_8.png` / `page_10.png` / `page_12.png` / `page_13.png`：论文 PDF 页面预览，用于人工检查裁图区域。

### `words/redrawn_figures/`

- `bvh_instancing_redrawn.png`：重绘的 BVH / Instancing 结构图。
- `point_query_redrawn.png`：重绘的点查询原理图。
- `range_intersects_redrawn.png`：重绘的范围相交原理图。
- `ray_multicast_redrawn.png`：重绘的 Ray Multicast 示意图。
- `point_query_reported_redrawn.png`：根据公开日志重画的点查询性能图。
- `range_intersects_reported_redrawn.png`：根据公开日志重画的范围相交性能图。
- `parallelism_reported_redrawn.png`：根据公开日志重画的并行度效果图。
- `update_reported_redrawn.png`：根据公开日志重画的更新性能图。
- `pip_reported_redrawn.png`：根据公开日志重画的 PIP 性能图。

### `words/skills/`

- `doc/`：下载的 DOCX 处理 skill。
- `pdf/`：下载的 PDF 处理 skill。
- `undergraduate-thesis-writing/`：为当前毕业论文任务定制的写作 skill。

其中：

- `SKILL.md`：skill 主说明
- `agents/openai.yaml`：skill UI 元数据
- `references/`：skill 参考资料

---

## 8. 哪些目录最值得你优先读

如果你是为了理解“这个项目到底怎么跑”的主线，建议优先读：

1. [README.md](</e:/course/graduation_design/PPoPPAE/README.md>)
2. [runme.sh](</e:/course/graduation_design/PPoPPAE/runme.sh>)
3. [expr/query/query.sh](</e:/course/graduation_design/PPoPPAE/expr/query/query.sh>)
4. [SpatialQueryBenchmark/src/query/query.cpp](</e:/course/graduation_design/PPoPPAE/SpatialQueryBenchmark/src/query/query.cpp>)
5. [SpatialQueryBenchmark/src/query/rtspatial/point_query.cu](</e:/course/graduation_design/PPoPPAE/SpatialQueryBenchmark/src/query/rtspatial/point_query.cu>)
6. [RTSpatial/include/rtspatial/spatial_index.cuh](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh>)
7. [RTSpatial/src/shaders/shaders_contains_point_query_2d.cu](</e:/course/graduation_design/PPoPPAE/RTSpatial/src/shaders/shaders_contains_point_query_2d.cu>)

如果你是为了理解“库设计”，建议优先读：

1. [RTSpatial/README.md](</e:/course/graduation_design/PPoPPAE/RTSpatial/README.md>)
2. [RTSpatial/include/rtspatial/rtspatial.h](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/rtspatial.h>)
3. [RTSpatial/include/rtspatial/spatial_index.cuh](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/spatial_index.cuh>)
4. [RTSpatial/include/rtspatial/details/rt_engine.h](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/details/rt_engine.h>)
5. [RTSpatial/include/rtspatial/geom/envelope.cuh](</e:/course/graduation_design/PPoPPAE/RTSpatial/include/rtspatial/geom/envelope.cuh>)

---

## 9. 备注

如果你真的想做到“第三方目录每个 vendor 文件也逐个说明”，还可以继续往下展开：

- `SpatialQueryBenchmark/thirdparty/GLIN`
- `SpatialQueryBenchmark/thirdparty/ParGeo`
- `SpatialQueryBenchmark/thirdparty/lbvh`
- `RayJoin/deps/lbvh`

但那会非常长，而且大部分并不是你当前理解主线所必需的。
