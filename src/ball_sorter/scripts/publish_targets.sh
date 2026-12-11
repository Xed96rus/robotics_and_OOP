#!/usr/bin/env bash
# Publish a detector snapshot at 10 Hz. Run from a sourced ROS 2 workspace.
set -eu
exec ros2 topic pub --rate 10 /targets_detector/detected_targets \
  ball_sorting_interfaces/msg/DetectedTargets '{
    header: {stamp: now, frame_id: base_link},
    targets: [
      {name: green_1, color: green, position: {x: 0.18, y: 0.02, z: 0.03}},
      {name: red_1,   color: red,   position: {x: 0.20, y: 0.05, z: 0.03}},
      {name: blue_1,  color: blue,  position: {x: 0.24, y: 0.08, z: 0.03}}
    ]
  }'
