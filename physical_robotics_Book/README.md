# Physical AI & Humanoid Robotics Textbook

A comprehensive, unified technical textbook on "Physical AI & Humanoid Robotics" built with Docusaurus for documentation, Spec-Kit Plus for project structure, and Claude Code for content generation. The final deliverable is a fully generated Docusaurus book ready to be deployed to GitHub Pages.

## 📚 Table of Contents Structure

### Preface & Introduction: The Embodied AI Imperative
- 1.1 From Digital to Physical: Why Embodiment is the Next Frontier
- 1.2 Anatomy of a Modern Humanoid: Hardware and Software Stack
- 1.3 Course Map & Capstone Vision: The "Coffee Fetch Challenge"
- 1.4 Development Environment Setup: ROS 2, Gazebo, and Essential Packages

### Module 1: The Robotic Nervous System (ROS 2 Fundamentals)
- 2.1 Core Architecture: Nodes, Topics, Services, Actions
- 2.2 Communication in Practice: Pub/Sub and Client/Server with rclpy
- 2.3 Defining the Body: URDF/Xacro for Humanoid Robot Modeling
- 2.4 From Python to Motion: Sending Commands to Joint Controllers

### Module 2: The Digital Twin (Simulation in Gazebo & Unity)
- 3.1 Physics Simulation Fundamentals: Gravity, Collisions, Sensors
- 3.2 Building a World: Gazebo Models, Plugins, and World Files
- 3.3 High-Fidelity Perception: Using Unity for Realistic RGB-D & LiDAR
- 3.4 Spawning and Controlling Your Humanoid in Simulation

### Module 3: The AI-Robot Brain (Perception and Navigation)
- 4.1 Photorealism & Synthetic Data: Introduction to Isaac Sim
- 4.2 Accelerated Perception: Isaac ROS for VSLAM and Visual Odometry
- 4.3 Navigation for Bipeds: Configuring Nav2 for Dynamic Humanoid Locomotion

### Module 4: Vision-Language-Action (VLA) Convergence
- 5.1 Acoustic Perception: Robust Speech-to-Text with OpenAI Whisper (ROS 2 Node)
- 5.2 From Language to Task Graph: Cognitive Decomposition of Natural Language Commands
- 5.3 LLM-as-Planner: Implementing a Python ROS node that calls an LLM API
- 5.4 Action Orchestration: Parsing the LLM's plan into ROS 2 Service/Action Calls
- 5.5 End-to-End Pipeline: An Integrated VLA Demonstration

### Capstone Project: The Autonomous Humanoid
- 6.1 Capstone Project: The Coffee Fetch Challenge
- 6.2 Project Specification, Milestones, and Integration Guide

## 🎯 Core Philosophy: "Simulation to Reality"

Every theoretical concept culminates in a practical, implementable step within a humanoid robot simulation. The textbook prioritizes applied understanding over pure theory, with production-quality code examples ready for integration.

## 🤖 Technology Stack
- **Documentation Framework**: Docusaurus v3
- **Core Technologies**: ROS 2 (Humble), Gazebo (Garden), NVIDIA Isaac Sim 4.0+
- **Perception**: Isaac ROS, VSLAM, OpenAI Whisper
- **Navigation**: Nav2 for Dynamic Humanoid Locomotion
- **AI Integration**: Large Language Models for planning and task decomposition

## 📖 Key Features

### Mandatory Examples (All Implemented)
1. **Complete URDF snippet** for a humanoid torso with two shoulder joints (with visual, collision, and inertial tags)
2. **Production-quality Nav2 behavior tree** XML snippet for a simple humanoid navigation task
3. **Complete Python LLMPlannerNode class** that calls the OpenAI Chat Completions API and formats the response

### Code-First Pedagogy
- Each key concept is taught through executable code
- Complete, minimal Python nodes for ROS 2 examples
- Terminal output or expected topic data shown for all examples

### Visual Learning
- Mermaid.js diagrams for complex topics (VSLAM data fusion, ROS 2 node graphs, etc.)
- High-fidelity simulation examples with Unity and Isaac Sim

## 🚀 Quick Start

### Installation
```bash
# Navigate to the project directory
cd physical_robotics_Book

# Install dependencies
npm install
# or
yarn install
```

### Local Development
```bash
# Start the development server
npm start
# or
yarn start
```

This command starts a local development server and opens up a browser window. Most changes are reflected live without having to restart the server.

### Build for Production
```bash
npm run build
# or
yarn build
```

This command generates static content into the `build` directory and can be served using any static contents hosting service.

## Deployment

Using SSH:

```bash
USE_SSH=true yarn deploy
```

Not using SSH:

```bash
GIT_USER=<Your GitHub username> yarn deploy
```

If you are using GitHub pages for hosting, this command is a convenient way to build the website and push to the `gh-pages` branch.

Alternatively, the site is configured for automated GitHub Pages deployment via the workflow in `.github/workflows/deploy.yml`.

## 🎯 Target Audience
- Advanced undergraduate students
- Graduate students
- Professional engineers interested in the intersection of AI, Robotics, ROS 2, and high-fidelity simulation

## 📋 Prerequisites
- ROS 2 Humble Hawksbill
- Gazebo Garden
- Node.js 18+
- NVIDIA GPU for Isaac Sim (optional but recommended)

## 🏗️ Project Structure
```
docs/
├── 01-intro/           # Preface & Introduction
├── 02-module-1/        # ROS 2 Fundamentals
├── 03-module-2/        # Simulation
├── 04-module-3/        # Perception & Navigation
├── 05-module-4/        # VLA Convergence
└── 06-capstone/        # Capstone Project
```

## 🤝 Contributing
This textbook was generated using Spec-Kit Plus methodology with Claude Code for content generation. All contributions should maintain the "Simulation to Reality" philosophy and code-first pedagogy approach.

## 📄 License
This project is licensed under the MIT License - see the LICENSE file for details.

## 🎓 Learning Outcomes
By completing this textbook, students will:
- Master ROS 2 fundamentals and humanoid robot modeling
- Build and interact with high-fidelity digital twin environments
- Deploy GPU-accelerated perception and navigation stacks
- Integrate vision, language, and planning into a cohesive cognitive architecture
- Complete the "Coffee Fetch Challenge" - an autonomous humanoid task

---
*Created with ❤️ using Docusaurus, Spec-Kit Plus, and Claude Code*
