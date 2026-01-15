---
description: Verify the integrity of the Discovery Engine (Connectivity & Logic)
---

// turbo-all
1. Check System Health (ZMQ Connectivity)
   run_command(CommandLine="python DiscoveryEngine/health_check.py --mode connectivity", Cwd="c:\\Users\\jaredking\\dev.win\\AlgoLab\\MT5-AlgoLab", SafeToAutoRun=true, WaitMsBeforeAsync=5000)

// turbo-all
2. Run Logic Unit Tests
   run_command(CommandLine="python DiscoveryEngine/run_tests.py", Cwd="c:\\Users\\jaredking\\dev.win\\AlgoLab\\MT5-AlgoLab", SafeToAutoRun=true, WaitMsBeforeAsync=5000)
