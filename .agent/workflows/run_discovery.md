---
description: Execute the Discovery Engine to find strategy candidates
---

1. View Configuration
   view_file(AbsolutePath="c:\\Users\\jaredking\\dev.win\\AlgoLab\\MT5-AlgoLab\\DiscoveryEngine\\config\\strategies.json")

// turbo
2. Run Discovery Engine
   run_command(CommandLine="python DiscoveryEngine/main.py", Cwd="c:\\Users\\jaredking\\dev.win\\AlgoLab\\MT5-AlgoLab", SafeToAutoRun=true, WaitMsBeforeAsync=5000)
