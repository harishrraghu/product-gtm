---
name: product-intel
description: Analyze the codebase to extract product intelligence, run market research, build an ICP, and generate GTM assets. 
---
# Product Intel Pipeline

You are assisting the user in running the Product Intel pipeline.

1. **Root Directory**: First, determine the root directory of the project the user wants to analyze. If the current workspace is a monorepo (e.g. contains multiple sub-packages), ask the user which project they want to run the pipeline on.
2. **Initialize**: Determine the project name. If the `intel/<project-name>` folder does not exist, run the initialization command:
   ```bash
   python product_intel.py init --name <project-name> --repo <path-to-repo> --desc "<one-paragraph-description>"
   ```
3. **Execution**: Run the pipeline. The harness (e.g. `agy` or `claude`) will be auto-detected, but you can explicitly specify one if needed.
   ```bash
   python product_intel.py run all --project <project-name>
   ```
4. **Follow Up**: When it's done, you can summarize the results found in the `intel/<project-name>` directory.
