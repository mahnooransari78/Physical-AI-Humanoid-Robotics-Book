---
id: 1
title: "Create Project Constitution"
stage: constitution
date_iso: 2025-12-11
surface: agent
model: claude-sonnet-4-5-20250929
feature: none
branch: master
user: AK
command: /sp.constitution
labels: ["constitution", "setup", "physical-ai", "robotics"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files_yaml:
  - .specify/memory/constitution.md
tests_yaml: []
---

# Create Project Constitution

## User Input
```
# Project Title
Physical AI & Humanoid Robotics

# Project Goal
Create a comprehensive, unified technical textbook on "Physical AI & Humanoid Robotics" using Docusaurus for documentation, Spec-Kit Plus for project structure, and Claude Code for content generation. The final deliverable must be a fully generated Docusaurus book ready to be deployed to GitHub Pages.

# Target Audience
Advanced undergraduate students, graduate students, and professional engineers interested in the intersection of AI, Robotics, ROS 2, and high-fidelity simulation.

# Technical Toolchain
* **Documentation Framework:** Docusaurus
* **Project Structure/Specification:** Spec-Kit Plus (Focus on clear, modular documentation for technical content)
* **Content Generation:** Claude Code (Must generate content in Markdown format, optimized for Docusaurus docs structure)
* **Core Technologies:** ROS 2, Gazebo, Unity, NVIDIA Isaac Sim/ROS, Nav2, OpenAI Whisper, Large Language Models (LLMs).
1. Thematic and Pedagogical Constitution
Core Philosophy: "Simulation to Reality." Every theoretical concept must culminate in a practical, implementable step within a humanoid robot simulation. Prioritize applied understanding over pure theory.
Tone: Authoritative, technical, and future-focused. Write with the precision of an engineer and the vision of a researcher. Avoid academic filler and vague promises.
Primary he AI-Robot Brain (NVIDIA Isaac™ Ecosystem)

4.1 Photorealism & Synthetic Data: Introduction to Isaac Sim.

4.2 Accelerated Perception: Isaac ROS for VSLAM and Visual Odometry.

4.3 Navigation for Bipeds: Configuring Nav2 for Dynamic Humanoid Locomotion.

4.4 Manipulation: Motion Planning and IK for Arms & Hands.

Module 4: Vision-Language-Action (VLA) Convergence

5.1 Acoustic Perception: Robust Speech-to-Text with OpenAI Whisper (ROS 2 Node).

5.2 From Language to Task Graph: Cognitive Decomposition of Natural Language Commands.

5.3 LLM-as-Planner: Implementing a Python ROS node that calls an LLM API (e.g., OpenAI, Claude) to output a structured JSON action sequence.

5.4 Action Orchestration: Parsing the LLM's plan into ROS 2 Service/ActiTechnology Stack: ROS 2 (Humble/Humble), Gazebo (Garden), NVIDIA Isaac Sim 4.0+. Unity is covered as a high-fidelity tool for specific HRI visualization.
Module Missions:

Module 1: To master the robotic nervous system (ROS 2) and define a robot's physical body (URDF).

Module 2: To build and interact with high-fidelity digital twin environments.

Module 3: To deploy GPU-accelerated perception and navigation stacks for autonomous movement.

Module 4: To integrate vision, language, and planning into a cohesive cognitive architecture.

Style Enforcement:

Never explain basic Python, Git, or Linux commands.

Avoid deep dives into the training details of models like Whisper or GPT; treat them as tools with defined inputs/outputs.

All code must be production-quality snippets, ready for integration. No # TODO or [FILL LATER] comments.

Use concrete examples. Instead of "a robot can sense things," write "The simulated depth camera publishes a sensor_msgs/PointCloud2 message."



2. Structural Constitution (Docusaurus Book Hierarchy)
Table of Contents Structure:

Preface & Introduction: The Embodied AI Imperative

1.1 From Digital to Physical: Why Embodiment is the Next Frontier.

1.2 Anatomy of a Modern Humanoid: Hardware and Software Stack.

1.3 Course Map & Capstone Vision: The "Coffee Fetch Challenge".

1.4 Development Environment Setup: ROS 2, Gazebo, and Essential Packages.

Module 1: The Robotic Nervous System (ROS 2 Fundamentals)

2.1 Core Architecture: Nodes, Topics, Services, Actions.

2.2 Communication in Practice: Pub/Sub and Client/Server with rclpy.

2.3 Defining the Body: URDF/Xacro for Humanoid Robot Modeling.

2.4 From Python to Motion: Sending Commands to Joint Controllers.

Module 2: The Digital Twin (Simulation in Gazebo & Unity)

3.1 Physics Simulation Fundamentals: Gravity, Collisions, Sensors.

3.2 Building a World: Gazebo Models, Plugins, and World Files.

3.3 High-Fidelity Perception: Using Unity for Realistic RGB-D & LiDAR.

3.4 Spawning and Controlling Your Humanoid in Simulation.

Module 3: Ton calls.

5.5 End-to-End Pipeline: A Integrated VLA Demonstration.

Capstone Project: The Autonomous Humanoid

The Challenge: "The Coffee Fetch" – Navigate, locate, manipulate, and deliver.

Project Specification, Milestones, and Integration Guide.

Testing, Debugging, and Final Deployment Checklist.

3. Content Generation Laws
Code-First Pedagogy: Each key concept is taught through executable code. For ROS 2, provide complete, minimal Python nodes. Always show the terminal output or expected topic data.

Mandatory Examples: The book MUST include:

A complete URDF snippet for a humanoid torso with two shoulder joints.

A nav2_behavior_tree.xml snippet for a simple humanoid navigation task.

A Python class (LLMPlannerNode) that calls the OpenAI Chat Completions API and formats the response.

Diagrams & Visuals: Where complex (e.g., VSLAM data fusion, ROS 2 node graph), instruct the AI to describe a Mermaid.js diagram to be included in the Markdown, showing data flow between components.

4. Technical and Deployment Constitution
Repository Structure: Generate all content within a docs/ directory. Each chapter is a folder (e.g., docs/02-module-1/). All Markdown files must have correct Docusaurus frontmatter.

Versioning: The book is version: '1.0'.

CI/CD Pipeline: Provide the complete .github/workflows/deploy.yml GitHub Actions configuration to build the Docusaurus site and deploy it to the gh-pages branch on every push to main. The workflow must assume the standard Docusaurus structure.
```

## Response Summary
Created the initial project constitution for the Physical AI & Humanoid Robotics textbook project based on the user's specifications. The constitution establishes core principles including "Simulation to Reality" philosophy, "Code-First Pedagogy", "Production-Quality Code", "Technology Stack Adherence", "Applied Examples Focus", and "Docusaurus Documentation Standard". It also defines content standards, development workflow requirements, and governance rules aligned with the project's goals of creating a comprehensive technical textbook using Docusaurus, Spec-Kit Plus, and Claude Code.

## Outcome
The project constitution has been successfully created at `.specify/memory/constitution.md` with version 1.0.0, establishing the foundational principles and guidelines for developing the Physical AI & Humanoid Robotics textbook.

## Evaluation
The constitution addresses all the key requirements from the user input, including the core philosophy of "Simulation to Reality", technology stack adherence, mandatory examples, and module-based learning structure. The document is ready for use in guiding the development of the textbook content.