---
description: Switch MT5 symbol environment between Local (no suffix) and FTMO VPS (.sim suffix)
---

1. Show Current Environment Status
   run_command(CommandLine="python execution/switch_environment.py --status", Cwd="c:\\Users\\jaredking\\dev.win\\AlgoLab\\MT5-AlgoLab", SafeToAutoRun=true, WaitMsBeforeAsync=5000)

2. Select Target Environment
   ask_user(Question="Which environment do you want to switch to?", Options=["local - No symbol suffix (e.g., EURUSD)", "ftmo_vps - .sim suffix (e.g., EURUSD.sim)"])

3. Switch Environment
   if_answer_contains("local"):
     run_command(CommandLine="python execution/switch_environment.py --env local", Cwd="c:\\Users\\jaredking\\dev.win\\AlgoLab\\MT5-AlgoLab", SafeToAutoRun=true, WaitMsBeforeAsync=5000)
   if_answer_contains("ftmo_vps"):
     run_command(CommandLine="python execution/switch_environment.py --env ftmo_vps", Cwd="c:\\Users\\jaredking\\dev.win\\AlgoLab\\MT5-AlgoLab", SafeToAutoRun=true, WaitMsBeforeAsync=5000)

4. Verify Symbol Configuration
   run_command(CommandLine="python execution/symbol_config.py", Cwd="c:\\Users\\jaredking\\dev.win\\AlgoLab\\MT5-AlgoLab", SafeToAutoRun=true, WaitMsBeforeAsync=5000)
