import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

// This runs in Node.js - Don't use client-side code here (browser APIs, JSX...)

/**
 * Creating a sidebar enables you to:
 - create an ordered group of docs
 - render a sidebar for each doc of that group
 - provide next/previous navigation

 The sidebars can be generated from the filesystem, or explicitly defined here.

 Create as many sidebars as you want.
 */
const sidebars: SidebarsConfig = {
  // Manual sidebar structure following the textbook modules
  tutorialSidebar: [
    {
      type: 'category',
      label: 'Preface & Introduction: The Embodied AI Imperative',
      items: [
        'intro/1.1-embodied-ai-imperative',
        'intro/1.2-anatomy-humanoid',
        'intro/1.3-course-map-capstone',
        'intro/1.4-dev-environment-setup'
      ],
    },
    {
      type: 'category',
      label: 'Module 1: The Robotic Nervous System (ROS 2 Fundamentals)',
      items: [
        'module-1/2.1-core-architecture',
        'module-1/2.2-communication-practice',
        'module-1/2.3-defining-the-body',
        'module-1/2.4-python-to-motion'
      ],
    },
    {
      type: 'category',
      label: 'Module 2: The Digital Twin (Simulation in Gazebo & Unity)',
      items: [
        'module-2/3.1-physics-simulation-fundamentals',
        'module-2/3.2-building-world',
        'module-2/3.3-high-fidelity-perception',
        'module-2/3.4-spawning-controlling-humanoid'
      ],
    },
    {
      type: 'category',
      label: 'Module 3: The AI-Robot Brain (Perception and Navigation)',
      items: [
        'module-3/4.1-photorealism-synthetic-data',
        'module-3/4.2-accelerated-perception',
        'module-3/4.3-navigation-for-bipeds'
      ],
    },
    {
      type: 'category',
      label: 'Module 4: Vision-Language-Action (VLA) Convergence',
      items: [
        'module-4/5.1-acoustic-perception',
        'module-4/5.2-language-task-graph',
        'module-4/5.3-llm-as-planner',
        'module-4/5.4-action-orchestration',
        'module-4/5.5-end-to-end-pipeline'
      ],
    },
    {
      type: 'category',
      label: 'Capstone Project: The Autonomous Humanoid',
      items: [
        'capstone/6.1-capstone-project',
        'capstone/6.2-project-specification'
      ],
    },
    {
      type: 'category',
      label: 'AI Assistant',
      items: [
        'tutorial-basics/rag-chatbot'
      ],
    }
  ],
};

export default sidebars;
