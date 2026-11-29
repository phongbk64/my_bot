/*
Developer: Chunran Zheng <zhengcr@connect.hku.hk>
This file is subject to the terms and conditions in LICENSE.
*/
#ifndef DATA_PREPROCESS_HPP
#define DATA_PREPROCESS_HPP

#include "common_lib.h"
#include "fast_calib/msg/custom_msg.hpp"
#include <rosbag2_cpp/reader.hpp>
#include <rosbag2_storage/storage_filter.hpp>
#include <sensor_msgs/point_cloud2_iterator.hpp>
#include <rclcpp/serialization.hpp>

// ROS 1 .bag files must be converted to rosbag2 before reading.
enum class LiDARType : int { Unknown = 0, Solid = 1, Mech = 2 };

class DataPreprocess {
public:
  pcl::PointCloud<Common::Point>::Ptr cloud_input_;
  cv::Mat img_input_;
  LiDARType lidar_type_{LiDARType::Unknown};
  LiDARType lidarType() const { return lidar_type_; }

  explicit DataPreprocess(const Params &params)
      : cloud_input_(new pcl::PointCloud<Common::Point>) {
    img_input_ = cv::imread(params.image_path, cv::IMREAD_COLOR);
    if (img_input_.empty())
      throw std::runtime_error("Cannot load image: " + params.image_path);
    if (std::filesystem::path(params.bag_path).extension() == ".bag")
      throw std::runtime_error("ROS 1 .bag is unsupported; convert it to rosbag2 first");

    rosbag2_cpp::Reader reader;
    reader.open(params.bag_path);
    std::string type;
    for (const auto &topic : reader.get_all_topics_and_types()) {
      if (topic.name == params.lidar_topic) {
        type = topic.type;
        if (topic.serialization_format != "cdr")
          throw std::runtime_error("Only CDR rosbag2 serialization is supported");
        break;
      }
    }
    const bool livox = type == "livox_ros_driver2/msg/CustomMsg" ||
                       type == "livox_ros_driver/msg/CustomMsg" ||
                       type == "fast_calib/msg/CustomMsg";
    if (!livox && type != "sensor_msgs/msg/PointCloud2")
      throw std::runtime_error("Missing or unsupported LiDAR topic " + params.lidar_topic +
                               " (type: " + type + ")");
    rosbag2_storage::StorageFilter filter;
    filter.topics = {params.lidar_topic};
    reader.set_filter(filter);
    bool classified = false;
    while (reader.has_next()) {
      auto record = reader.read_next();
      rclcpp::SerializedMessage serialized(*record->serialized_data);
      if (livox) {
        // Livox driver 1/2 ROS 2 CustomMsg uses the same field layout as
        // our internal decoding schema. This reads CDR only, not ROS 1 bytes.
        fast_calib::msg::CustomMsg msg;
        rclcpp::Serialization<fast_calib::msg::CustomMsg> decoder;
        decoder.deserialize_message(&serialized, &msg);
        if (msg.point_num != msg.points.size())
          throw std::runtime_error("Livox point_num does not match points.size()");
        lidar_type_ = LiDARType::Solid;
        for (const auto &pt : msg.points) {
          Common::Point p;
          p.x = pt.x; p.y = pt.y; p.z = pt.z; p.ring = pt.line;
          if (pcl::isFinite(p)) cloud_input_->push_back(p);
        }
      } else {
        sensor_msgs::msg::PointCloud2 msg;
        rclcpp::Serialization<sensor_msgs::msg::PointCloud2> decoder;
        decoder.deserialize_message(&serialized, &msg);
        bool has_ring = false;
        for (const auto &field : msg.fields) {
          if (field.name == "ring") {
            if (field.datatype != sensor_msgs::msg::PointField::UINT16)
              throw std::runtime_error("PointCloud2 ring field must be UINT16");
            has_ring = true;
          }
        }
        const auto current_type = has_ring ? LiDARType::Mech : LiDARType::Solid;
        if (classified && current_type != lidar_type_)
          throw std::runtime_error("Inconsistent ring field across point clouds");
        lidar_type_ = current_type;
        classified = true;
        for (const std::string axis : {"x", "y", "z"}) {
          auto field = std::find_if(msg.fields.begin(), msg.fields.end(),
            [&](const auto &f) { return f.name == axis; });
          if (field == msg.fields.end() || field->datatype != sensor_msgs::msg::PointField::FLOAT32)
            throw std::runtime_error("PointCloud2 requires FLOAT32 x, y, z fields");
        }
        const uint16_t endian_probe = 1;
        if (msg.is_bigendian != (*reinterpret_cast<const uint8_t *>(&endian_probe) == 0))
          throw std::runtime_error("PointCloud2 byte order differs from host");
        if (msg.row_step < static_cast<size_t>(msg.width) * msg.point_step ||
            msg.data.size() < static_cast<size_t>(msg.row_step) * msg.height)
          throw std::runtime_error("Invalid PointCloud2 data size/row_step");
        for (const auto &field : msg.fields) {
          if (field.name == "x" || field.name == "y" || field.name == "z" || field.name == "ring") {
            const size_t bytes = field.name == "ring" ? 2 : 4;
            if (field.count != 1 || static_cast<size_t>(field.offset) + bytes > msg.point_step)
              throw std::runtime_error("Invalid PointCloud2 field offset/count");
          }
        }
        if (msg.width == 0 || msg.height == 0) continue;
        // Row iterators preserve organized clouds with padding at row boundaries.
        sensor_msgs::msg::PointCloud2 row_msg;
        row_msg.fields = msg.fields;
        row_msg.width = msg.width;
        row_msg.point_step = msg.point_step;
        row_msg.row_step = msg.row_step;
        row_msg.is_bigendian = msg.is_bigendian;
        for (uint32_t row = 0; row < msg.height; ++row) {
          row_msg.height = 1;
          row_msg.data.assign(msg.data.begin() + row * msg.row_step,
                              msg.data.begin() + (row + 1) * msg.row_step);
          sensor_msgs::PointCloud2ConstIterator<float> x(row_msg, "x"), y(row_msg, "y"), z(row_msg, "z");
          std::unique_ptr<sensor_msgs::PointCloud2ConstIterator<uint16_t>> ring;
          if (has_ring) ring = std::make_unique<sensor_msgs::PointCloud2ConstIterator<uint16_t>>(row_msg, "ring");
          for (uint32_t i = 0; i < msg.width; ++i, ++x, ++y, ++z) {
            Common::Point p;
            p.x = *x; p.y = *y; p.z = *z;
            p.ring = ring ? **ring : 0xFFFF;
            if (ring) ++(*ring);
            if (pcl::isFinite(p)) cloud_input_->push_back(p);
          }
        }
      }
    }
    if (cloud_input_->empty())
      throw std::runtime_error("No finite LiDAR points found on " + params.lidar_topic);
    RCLCPP_INFO(rclcpp::get_logger("fast_calib"), "Loaded %zu points", cloud_input_->size());
  }
};
using DataPreprocessPtr = std::shared_ptr<DataPreprocess>;
#endif
