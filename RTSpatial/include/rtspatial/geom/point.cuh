#ifndef RTSPATIAL_GEOM_POINT_H
#define RTSPATIAL_GEOM_POINT_H
#include <vector_types.h>

#include "rtspatial/utils/util.h"
namespace rtspatial {

template <typename COORD_T, int N_DIMS>
class Point {};

template <>
class Point<float, 2> {
 public:
  using coord_t = float;
  static constexpr int n_dims = 2;
  Point() = default;

  DEV_HOST Point(const float2& p) : p_(p) {}

  DEV_HOST Point(float x, float y) {
    p_.x = x;
    p_.y = y;
  }

  DEV_HOST_INLINE float get_x() const { return p_.x; }

  DEV_HOST_INLINE void set_x(float x) { p_.x = x; }

  DEV_HOST_INLINE float get_y() const { return p_.y; }

  DEV_HOST_INLINE void set_y(float y) { p_.y = y; }

  DEV_HOST_INLINE int get_n_dims() const { return n_dims; }

  DEV_HOST_INLINE coord_t get_coordinate(int dim) const {
    assert(dim < 2);
    return reinterpret_cast<const float*>(&p_)[dim];
  }

 private:
  float2 p_;
};

template <>
class Point<double, 2> {
 public:
  using coord_t = double;
  static constexpr int n_dims = 2;
  Point() = default;

  DEV_HOST Point(const double2& p) : p_(p) {}

  DEV_HOST Point(double x, double y) {
    p_.x = x;
    p_.y = y;
  }

  DEV_HOST_INLINE double get_x() const { return p_.x; }

  DEV_HOST_INLINE void set_x(double x) { p_.x = x; }

  DEV_HOST_INLINE double get_y() const { return p_.y; }

  DEV_HOST_INLINE void set_y(double y) { p_.y = y; }

  DEV_HOST_INLINE int get_n_dims() const { return n_dims; }

  DEV_HOST_INLINE coord_t get_coordinate(int dim) const {
    assert(dim < 2);
    return reinterpret_cast<const double*>(&p_)[dim];
  }

 private:
  double2 p_;
};

template <>
class Point<float, 3> {
 public:
  using coord_t = float;
  static constexpr int n_dims = 3;
  Point() = default;

  DEV_HOST Point(const float3& p) : p_(p) {}

  DEV_HOST Point(float x, float y, float z) {
    p_.x = x;
    p_.y = y;
    p_.z = z;
  }

  DEV_HOST_INLINE float get_x() const { return p_.x; }

  DEV_HOST_INLINE void set_x(float x) { p_.x = x; }

  DEV_HOST_INLINE float get_y() const { return p_.y; }

  DEV_HOST_INLINE void set_y(float y) { p_.y = y; }

  DEV_HOST_INLINE float get_z() const { return p_.z; }

  DEV_HOST_INLINE void set_z(float z) { p_.z = z; }

  DEV_HOST_INLINE int get_n_dims() const { return n_dims; }

  DEV_HOST_INLINE coord_t get_coordinate(int dim) const {
    assert(dim < 3);
    return reinterpret_cast<const float*>(&p_)[dim];
  }

 private:
  float3 p_;
};

template <>
class Point<double, 3> {
 public:
  using coord_t = double;
  static constexpr int n_dims = 3;
  Point() = default;

  DEV_HOST Point(const double3& p) : p_(p) {}

  DEV_HOST Point(double x, double y, double z) {
    p_.x = x;
    p_.y = y;
    p_.z = z;
  }

  DEV_HOST_INLINE double get_x() const { return p_.x; }

  DEV_HOST_INLINE void set_x(double x) { p_.x = x; }

  DEV_HOST_INLINE double get_y() const { return p_.y; }

  DEV_HOST_INLINE void set_y(double y) { p_.y = y; }

  DEV_HOST_INLINE double get_z() const { return p_.z; }

  DEV_HOST_INLINE void set_z(double z) { p_.z = z; }

  DEV_HOST_INLINE int get_n_dims() const { return n_dims; }

  DEV_HOST_INLINE coord_t get_coordinate(int dim) const {
    assert(dim < 3);
    return reinterpret_cast<const double*>(&p_)[dim];
  }

 private:
  double3 p_;
};

}  // namespace rtspatial
#endif  // RTSPATIAL_GEOM_POINT_H
