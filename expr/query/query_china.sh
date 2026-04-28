#!/usr/bin/env bash

get_script_dir() {
  local source="${BASH_SOURCE[0]}"
  while [ -h "$source" ]; do
    local dir
    dir=$(dirname "$source")
    source=$(readlink "$source")
    [[ $source != /* ]] && source="$dir/$source"
  done
  echo "$(cd -P "$(dirname "$source")" >/dev/null 2>&1 && pwd)"
}
script_dir=$(get_script_dir)

source "${script_dir}/../common.sh"

log_dir="${script_dir}/logs/china"

function run_point_query_contains_china() {
  query_type="point-contains"
  index_type="$1"
  for wkt_file in "${CHINA_DATASET_WKT_FILES[@]}"; do
    query_dir="${QUERY_ROOT}/${query_type}_queries_${CONTAINS_QUERY_SIZE}"
    query="${query_dir}/${wkt_file}"
    log="${log_dir}/${query_type}_queries_${CONTAINS_QUERY_SIZE}/${index_type}/${wkt_file}.log"

    if [[ ! -f "${log}" ]]; then
      echo "${log}" | xargs dirname | xargs mkdir -p
      echo "Running China point query $query"
      if [[ $index_type == "cuspatial" ]]; then
        cmd="conda run -n ppopp-ae-rapids --live-stream python3 ${script_dir}/cuspatial_point_contains.py ${CHINA_DATASET_ROOT}/${wkt_file} $query"
      else
        cmd="$BENCHMARK_ROOT/query -geom ${CHINA_DATASET_ROOT}/${wkt_file} \
        -query $query \
        -serialize $SERIALIZE_ROOT \
        -query_type $query_type \
        -index_type $index_type \
        -load_factor 0.0001"
      fi
      echo "$cmd" >"${log}.tmp"
      eval "$cmd" 2>&1 | tee -a "${log}.tmp"
      if grep -q "Query Time" "${log}.tmp"; then
        mv "${log}.tmp" "${log}"
      fi
    fi
  done
}

function run_range_query_contains_china() {
  query_type="range-contains"
  index_type="$1"
  for wkt_file in "${CHINA_DATASET_WKT_FILES[@]}"; do
    query_dir="${QUERY_ROOT}/${query_type}_queries_${CONTAINS_QUERY_SIZE}"
    query="${query_dir}/${wkt_file}"
    log="${log_dir}/${query_type}_queries_${CONTAINS_QUERY_SIZE}/${index_type}/${wkt_file}.log"

    if [[ ! -f "${log}" ]]; then
      echo "${log}" | xargs dirname | xargs mkdir -p
      echo "Running China range-contains query $query"
      cmd="$BENCHMARK_ROOT/query -geom ${CHINA_DATASET_ROOT}/${wkt_file} \
        -query $query \
        -serialize $SERIALIZE_ROOT \
        -query_type $query_type \
        -index_type $index_type \
        -load_factor 0.001"
      echo "$cmd" >"${log}.tmp"
      eval "$cmd" 2>&1 | tee -a "${log}.tmp"
      if grep -q "Query Time" "${log}.tmp"; then
        mv "${log}.tmp" "${log}"
      fi
    fi
  done
}

function run_range_query_intersects_china() {
  query_type="range-intersects"
  index_type="$1"
  for wkt_file in "${CHINA_DATASET_WKT_FILES[@]}"; do
    for ((i = 0; i < ${#RANGE_QUERY_INTERSECTS_SELECTIVITIES[@]}; i++)); do
      selectivity=${RANGE_QUERY_INTERSECTS_SELECTIVITIES[$i]}
      load_factor=${RANGE_QUERY_INTERSECTS_LOAD_FACTORS[$i]}
      query_dir="${QUERY_ROOT}/${query_type}_select_${selectivity}_queries_${INTERSECTS_QUERY_SIZE}"
      query="${query_dir}/${wkt_file}"
      log="${log_dir}/${query_type}_select_${selectivity}_queries_${INTERSECTS_QUERY_SIZE}/${index_type}/${wkt_file}.log"

      if [[ ! -f "${log}" ]]; then
        echo "${log}" | xargs dirname | xargs mkdir -p
        echo "Running China range-intersects query $query"
        cmd="$BENCHMARK_ROOT/query -geom ${CHINA_DATASET_ROOT}/${wkt_file} \
          -query $query \
          -serialize $SERIALIZE_ROOT \
          -query_type ${query_type} \
          -index_type $index_type \
          -load_factor $load_factor"
        echo "$cmd" >"${log}.tmp"
        eval "$cmd" 2>&1 | tee -a "${log}.tmp"
        if grep -q "Query Time" "${log}.tmp"; then
          mv "${log}.tmp" "${log}"
        fi
      fi
    done
  done
}

CPU=0
GPU=0
for i in "$@"; do
  case $i in
  --cpu)
    CPU=1
    shift
    ;;
  --gpu)
    GPU=1
    shift
    ;;
  *)
    echo "Invalid option: $1"
    exit 1
    ;;
  esac
done

if [[ $CPU -eq 1 ]]; then
  for index_type in "rtree" "cgal" "pargeo"; do
    run_point_query_contains_china "$index_type"
  done

  for index_type in "rtree" "glin"; do
    run_range_query_contains_china "$index_type"
    run_range_query_intersects_china "$index_type"
  done
fi

if [[ $GPU -eq 1 ]]; then
  for index_type in "lbvh" "rtspatial" "cuspatial"; do
    run_point_query_contains_china "$index_type"
  done

  for index_type in "lbvh" "rtspatial"; do
    run_range_query_contains_china "$index_type"
    run_range_query_intersects_china "$index_type"
  done
fi
