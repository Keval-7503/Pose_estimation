I built a 6D pose estimation pipeline for elongated objects using synthetic RGB-D data generated in Blender.

The project focuses on objects like chains, toy trains, and robotic arms, where pose estimation becomes harder because of elongated geometry, partial symmetry, and occlusion.

What I built:
- Synthetic RGB-D dataset generation in Blender
- RGB, depth, object mask, occluder mask, camera intrinsics, and JSON pose annotations
- Clean and occluded dataset splits
- PnP + RANSAC baseline
- Depth-to-ICP + PnP baseline
- Pose evaluation setup using reprojection error, R/T error, ADD, ADD-S, and occlusion-based analysis
- Result visualization with projected pose/keypoint overlays
- Explainability-style focus visualization to inspect which visible regions support the pose estimate

I'm sharing a short animation of the pose result and XAI/focus visualization because for robotics perception, the question is not only "did the pose look correct?" but also "what visual evidence supported the estimate?"

I'm actively looking for Computer Vision, Robotics Perception, Machine Learning, or AI Engineering roles where I can work on real-world visual intelligence systems.

GitHub: [add your repo link]

#ComputerVision #Robotics #MachineLearning #PoseEstimation #6DPoseEstimation #SyntheticData #Blender #OpenCV #RGBD #ExplainableAI #XAI #RoboticsPerception #AIEngineer #OpenToWork #Hiring
