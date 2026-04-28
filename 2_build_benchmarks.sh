#!/usr/bin/env bash
set -e

source ./common.sh

pushd "$AE_HOME"

if [[ ! -f "$AE_HOME/.benchmark" || ! -x "$AE_HOME/SpatialQueryBenchmark/build/gen" || ! -x "$AE_HOME/SpatialQueryBenchmark/build/query" ]]; then
  pushd SpatialQueryBenchmark
  mkdir -p build
  pushd build
  cmake .. -DCMAKE_PREFIX_PATH="$AE_DEPS_DIR" -DUSE_GPU="$AE_BUILD_GPU" -DCMAKE_BUILD_TYPE=Release
  make gen -j
  make query -j
  if [[ "$AE_BUILD_GPU" == "ON" ]]; then
    make pip -j
  fi
  popd # build
  popd # SpatialQueryBenchmark
  touch "$AE_HOME/.benchmark"
fi

if [[ ! -f "$AE_HOME/.rayjoin" ]]; then
  pushd RayJoin
  mkdir -p build
  pushd build
  cmake .. -DCMAKE_PREFIX_PATH="$AE_DEPS_DIR" -DCMAKE_BUILD_TYPE=Release
  make query_exec
  popd # build
  popd # RayJoin
  touch "$AE_HOME/.rayjoin"
fi

popd # AE_HOME
