---
description: Setup the Python environment for Discovery Engine
---

// turbo-all
1. Install Python Dependencies
   run_command(CommandLine="pip install -r DiscoveryEngine/requirements.txt", Cwd="c:\\Users\\jaredking\\dev.win\\AlgoLab\\MT5-AlgoLab", SafeToAutoRun=true, WaitMsBeforeAsync=300000)

// turbo-all
2. Install Development Dependencies
   run_command(CommandLine="pip install pytest", Cwd="c:\\Users\\jaredking\\dev.win\\AlgoLab\\MT5-AlgoLab", SafeToAutoRun=true, WaitMsBeforeAsync=300000)

3. Verify Installation
   run_command(CommandLine="python DiscoveryEngine/health_check.py --mode data", Cwd="c:\\Users\\jaredking\\dev.win\\AlgoLab\\MT5-AlgoLab", SafeToAutoRun=true, WaitMsBeforeAsync=5000)
