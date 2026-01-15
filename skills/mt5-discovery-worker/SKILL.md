---
name: mt5-discovery-worker
description: MT5 Expert Advisor that acts as a ZeroMQ server to provide indicator and price data to the Discovery Engine.
---

# MT5 Discovery Worker

This skill manages the MT5 side of the Discovery Engine. It provides a ZeroMQ server that listens for data requests on port 5555.

## Setup

1. **Indicator Catalog**: Ensure indicators listed in `DiscoveryEngine/config/strategies.json` are compiled and present in the `MQL5/Indicators` folder.
2. **Library**: Ensure the `mql-zmq` library is installed in MT5.
3. **Attach EA**: Attach `ZeroMQ_Server.mq5` to any chart.
4. **Allow DLLs**: Ensure "Allow DLL imports" is checked in Tools > Options > Expert Advisors.

## Verification
After attaching the EA, look at the **Experts** tab in the Terminal:
- Expect: `ZeroMQ Server bound to tcp://*:5555`
- If you run `health_check.py`, expect: `Client Heartbeat Received`

## Key Files
- `MT5/Experts/DiscoveryEngine/ZeroMQ_Server.mq5`: The main EA source code.
