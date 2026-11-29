#include <gtest/gtest.h>
#include "data_preprocess.hpp"
#include <rosbag2_cpp/writer.hpp>
#include <sensor_msgs/point_cloud2_iterator.hpp>
#include <unistd.h>

class BagReaderTest : public ::testing::Test {
protected:
  std::filesystem::path temp;
  Params params{};
  void SetUp() override {
    char pattern[] = "/tmp/fast_calib_test_XXXXXX";
    temp = mkdtemp(pattern);
    params.bag_path = (temp / "bag").string();
    params.image_path = (temp / "image.png").string();
    params.lidar_topic = "/lidar";
    cv::imwrite(params.image_path, cv::Mat::zeros(10, 10, CV_8UC3));
  }
  void TearDown() override { std::filesystem::remove_all(temp); }
  template<class Msg>
  void write(const Msg &msg, const std::string &type, const std::string &storage = "sqlite3") {
    rosbag2_cpp::Writer writer;
    rosbag2_storage::StorageOptions options;
    options.uri = params.bag_path;
    options.storage_id = storage;
    writer.open(options);
    auto serialized = std::make_shared<rclcpp::SerializedMessage>();
    rclcpp::Serialization<Msg> codec;
    codec.serialize_message(&msg, serialized.get());
    writer.write(serialized, params.lidar_topic, type, rclcpp::Time(1, 0));
    writer.close();
  }
  sensor_msgs::msg::PointCloud2 points(bool ring) {
    sensor_msgs::msg::PointCloud2 msg;
    sensor_msgs::PointCloud2Modifier modifier(msg);
    if (ring) modifier.setPointCloud2Fields(4, "x", 1, 7, "y", 1, 7, "z", 1, 7, "ring", 1, 4);
    else modifier.setPointCloud2FieldsByString(1, "xyz");
    modifier.resize(3);
    sensor_msgs::PointCloud2Iterator<float> x(msg, "x"), y(msg, "y"), z(msg, "z");
    for (int i = 0; i < 3; ++i, ++x, ++y, ++z) { *x = i + 1; *y = 2; *z = 3; }
    // One invalid return must not enter calibration.
    sensor_msgs::PointCloud2Iterator<float> bad(msg, "x");
    bad += 2; *bad = std::numeric_limits<float>::quiet_NaN();
    if (ring) {
      sensor_msgs::PointCloud2Iterator<uint16_t> r(msg, "ring");
      *r = 7; ++r; *r = 8;
    }
    return msg;
  }
};

TEST_F(BagReaderTest, MechanicalPointCloudAndNanFiltering) {
  write(points(true), "sensor_msgs/msg/PointCloud2");
  DataPreprocess data(params);
  ASSERT_EQ(data.cloud_input_->size(), 2u);
  EXPECT_EQ(data.lidarType(), LiDARType::Mech);
  EXPECT_EQ(data.cloud_input_->at(1).ring, 8);
  EXPECT_FLOAT_EQ(data.cloud_input_->at(1).x, 2);
}

TEST_F(BagReaderTest, OrganizedRowsWithPaddingAndNoRing) {
  auto msg = points(false);
  msg.width = 1; msg.height = 3;
  msg.row_step = msg.point_step + 4;
  auto original = msg.data;
  msg.data.assign(msg.row_step * msg.height, 0);
  for (size_t row = 0; row < 3; ++row)
    std::copy_n(original.begin() + row * msg.point_step, msg.point_step,
                msg.data.begin() + row * msg.row_step);
  write(msg, "sensor_msgs/msg/PointCloud2", "mcap");
  DataPreprocess data(params);
  ASSERT_EQ(data.cloud_input_->size(), 2u);
  EXPECT_EQ(data.lidarType(), LiDARType::Solid);
  EXPECT_EQ(data.cloud_input_->at(1).ring, 0xFFFF);
  EXPECT_FLOAT_EQ(data.cloud_input_->at(1).x, 2);
}

TEST_F(BagReaderTest, LivoxCdrSchemaAndRing) {
  fast_calib::msg::CustomMsg msg;
  msg.point_num = 1;
  fast_calib::msg::CustomPoint point;
  point.x = 1; point.y = 2; point.z = 3; point.line = 9;
  msg.points.push_back(point);
  write(msg, "livox_ros_driver2/msg/CustomMsg");
  DataPreprocess data(params);
  ASSERT_EQ(data.cloud_input_->size(), 1u);
  EXPECT_EQ(data.lidarType(), LiDARType::Solid);
  EXPECT_EQ(data.cloud_input_->at(0).ring, 9);
  EXPECT_FLOAT_EQ(data.cloud_input_->at(0).z, 3);
}

TEST_F(BagReaderTest, RejectMissingTopicAndInvalidLayout) {
  auto msg = points(true);
  write(msg, "sensor_msgs/msg/PointCloud2");
  params.lidar_topic = "/missing";
  EXPECT_THROW(DataPreprocess data(params), std::runtime_error);
  params.lidar_topic = "/lidar";
  std::filesystem::remove_all(params.bag_path);
  msg.fields.back().offset = msg.point_step;
  write(msg, "sensor_msgs/msg/PointCloud2");
  EXPECT_THROW(DataPreprocess data(params), std::runtime_error);
}

TEST_F(BagReaderTest, RejectLegacyBagAndEmptyImage) {
  params.bag_path = "legacy.bag";
  EXPECT_THROW(DataPreprocess data(params), std::runtime_error);
  params.image_path = "missing.png";
  EXPECT_THROW(DataPreprocess data(params), std::runtime_error);
}
