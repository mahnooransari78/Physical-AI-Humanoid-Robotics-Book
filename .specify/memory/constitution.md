<!--
Sync Impact Report:
Version change: N/A → 1.0.0
Modified principles: N/A (new constitution)
Added sections: All sections (new constitution)
Removed sections: N/A
Templates requiring updates: ⚠ Pending: .specify/templates/plan-template.md, .specify/templates/spec-template.md, .specify/templates/tasks-template.md
Follow-up TODOs: None
-->
# Physical AI & Humanoid Robotics Constitution

## Core Principles

### I. Simulation to Reality
Every theoretical concept must culminate in a practical, implementable step within a humanoid robot simulation. Prioritize applied understanding over pure theory. All content must bridge the gap from digital concepts to physical robot implementation.

### II. Code-First Pedagogy
Each key concept is taught through executable code. For ROS 2, provide complete, minimal Python nodes. Always show the terminal output or expected topic data. Students learn by doing, not just reading.

### III. Production-Quality Code (NON-NEGOTIABLE)
All code examples must be production-ready snippets, ready for integration. No # TODO or [FILL LATER] comments. Code must be immediately usable in real projects without further refinement.

### IV. Technology Stack Adherence
Maintain strict adherence to the core technology stack: ROS 2 (Humble), Gazebo (Garden), NVIDIA Isaac Sim 4.0+, Unity for high-fidelity visualization, Nav2 for navigation, OpenAI Whisper for speech recognition, and LLMs for planning. All examples must be compatible with these technologies.

### V. Applied Examples Focus
Use concrete examples instead of abstract concepts. Instead of "a robot can sense things," write "The simulated depth camera publishes a sensor_msgs/PointCloud2 message." All examples must reflect real-world robotics applications.

### VI. Docusaurus Documentation Standard
All content must follow Docusaurus documentation structure with proper frontmatter. Repository structure: Generate all content within a docs/ directory. Each chapter is a folder (e.g., docs/02-module-1/). Maintain consistent versioning: '1.0' for the textbook.

## Content Standards

### Technical Depth Requirements
Content must be authoritative, technical, and future-focused. Write with the precision of an engineer and the vision of a researcher. Avoid academic filler and vague promises. Never explain basic Python, Git, or Linux commands as these are assumed prerequisites.

### Mandatory Examples
The textbook MUST include: A complete URDF snippet for a humanoid torso with two shoulder joints. A nav2_behavior_tree.xml snippet for a simple humanoid navigation task. A Python class (LLMPlannerNode) that calls the OpenAI Chat Completions API and formats the response. All examples must be immediately executable in the target environment.

### Visual and Diagram Requirements
Where concepts are complex (e.g., VSLAM data fusion, ROS 2 node graph), include Mermaid.js diagrams showing data flow between components. All visuals must enhance understanding of the technical content and be integrated into the Markdown documentation.

## Development Workflow

### Module-Based Learning Structure
Content follows a clear module progression: Module 1: Master the robotic nervous system (ROS 2) and define robot's physical body (URDF). Module 2: Build and interact with high-fidelity digital twin environments. Module 3: Deploy GPU-accelerated perception and navigation stacks. Module 4: Integrate vision, language, and planning into cognitive architecture.

### Capstone Integration Requirement
All modules must culminate in the "Coffee Fetch Challenge" capstone project. Each module contributes specific capabilities needed for the final autonomous humanoid task. Content must clearly connect module learning objectives to capstone project requirements.

### Testing and Validation Standards
All code examples must be tested in the target simulation environment (Gazebo/Isaac Sim). Terminal outputs and expected behaviors must be verified and documented. All implementations must pass basic functionality tests before inclusion.

## Governance

Content generation follows the Spec-Kit Plus methodology with clear separation between specification, planning, and task execution. All contributions must align with the "Simulation to Reality" philosophy. Changes to core principles require explicit approval from project maintainers. All documentation must maintain backward compatibility in terms of conceptual flow, though technical examples may evolve with technology advances.

**Version**: 1.0.0 | **Ratified**: 2025-12-11 | **Last Amended**: 2025-12-11