# LibRTS Thesis Context

## Topic

- Core paper title: `LibRTS: A Spatial Indexing Library by Ray Tracing`
- Core project repository: `PPoPPAE`
- Main library directory: `RTSpatial/`

## Source-Backed Facts

- The paper studies how RT cores in modern GPUs can be repurposed as spatial indexing accelerators.
- The library supports point queries and range queries and aims to remain mutable under insert, delete, and update operations.
- The method addresses three main challenges:
  - Query translation into RT-friendly forms
  - Load balancing under the single-ray programming model
  - Mutability despite limited BVH update primitives
- The key techniques emphasized by the paper are:
  - Short-ray simulation for point queries
  - Range-contains reduction to point containment on rectangle centers
  - Range-intersects reformulation through diagonal or anti-diagonal intersection
  - `Ray Multicast` for load balancing
  - `Instancing` for insertion and deletion support

## Paper-Reported Environment

- GPU: NVIDIA RTX 3090
- CPU server: dual AMD EPYC 7713, 128 cores total
- OptiX: 8.0
- CUDA: 12.3
- cuSpatial version: 24.08
- Artifact evaluation notes require Linux, CUDA 12+, and NVIDIA Driver 535+

## Paper-Reported Datasets

- `USCounty`: 12.2K polygons
- `USCensus`: 248.9K polygons
- `USWater`: 463.6K polygons
- `EUParks`: 1.9M polygons
- `OSMLakes`: 8.3M polygons
- `OSMParks`: 11.5M polygons

## Paper-Reported Highlights

- Point query speedup: up to `85.1x` over LBVH
- Range-contains speedup: up to `94.0x` over LBVH
- Range-intersects speedup: up to `11.0x`
- PIP application speedup over RayJoin: up to `3.8x`

## Repository Facts Worth Mentioning

- `RTSpatial/README.md` describes RTSpatial as a library for fast spatial indexing.
- The repository depends on OptiX and CUDA and is intended for Linux-based builds.
- `RTSpatial/include/rtspatial/spatial_index.cuh` exposes an index class with:
  - `Init`
  - `Insert`
  - `Delete`
  - `Update`
  - `Query`
- The implementation includes adaptive parallelism estimation for range-intersects queries and memory-usage reporting.
- `SpatialQueryBenchmark/` provides benchmark code and baseline comparisons.

## Thesis Framing Suggestions

- Position the undergraduate thesis as:
  - a study and implementation analysis of RT-core-based spatial indexing, or
  - a design and evaluation report of an RT-core spatial indexing library based on LibRTS and RTSpatial.
- Do not over-claim complete originality if the main method directly follows the paper.
- A safe wording pattern is:
  - "This thesis is based on the LibRTS or RTSpatial design ideas, together with the local project implementation, and presents a structured implementation analysis and experimental summary of RT-core-based spatial indexing."

## Items That Usually Need Student Confirmation

- Exact Chinese thesis title required by the school
- Student information and advisor information
- Whether the school requires Chinese and English abstracts
- Whether paper-reported results can be used directly or must be labeled as reference results
- Whether the student has locally reproduced all experiments
