# Agent Directive: MQL5 ZeroMQ Bridge Developer

## Goal
Build the **MT5 Bridge** component of the Discovery Engine. This EA acts as a server, listening for ZeroMQ commands and returning indicator data.

## Context
We are building a decoupled research system. Python will send requests; MT5 will execute them. You are responsible for the **MT5 side** only.

## Requirements

### 1. Environment Setup
*   **Locate**: `C:\Users\jaredking\dev.win\AlgoLab\MT5-AlgoLab\Include\ZeroMQ` (Create if missing).
*   **Action**: Ensure `mql4zmq.mqh` (or compatible wrapper) is present.
*   **DLL**: Verify `libzmq.dll` and `mql4zmq.dll` are in functionality (conceptually) or provide instructions to User to place them.

### 2. Develop `ZeroMQ_Discovery_Server.mq5`
*   **Path**: `C:\Users\jaredking\dev.win\AlgoLab\MT5-AlgoLab\Experts\Discovery\ZeroMQ_Discovery_Server.mq5`
*   **Functionality**:
    *   **Init**: Bind to `REP` socket (e.g., port 5555).
    *   **Loop**: In `OnTimer()` (1ms or 10ms), check `ZmqSocketRecv`.
    *   **Protocol Handler**:
        *   `PING`: Reply `{"status": "ALIVE"}`.
        *   `GET_BUFFER`:
            *   Parse JSON (Indicator Name, Params, BufferIndex).
            *   Call `iCustom()` to get handle.
            *   Call `CopyBuffer()` to get last N bars.
            *   Serialize Array to JSON `[val1, val2, ...]`.
            *   Reply `{"status":"OK", "data": [...]}`.
        *   `RESET`: Delete all chart indicators.

### 3. Deliverables
*   `ZeroMQ_Discovery_Server.mq5` (Source Key).
*   `Response_Protocol.md` (Documentation of exactly what your JSON responses look like).

## Constraints
*   **NO TRADING LOGIC**. Do not open orders.
*   **Speed**: Optimize for minimal latency. Avoid string concatenations in tight loops if possible (use StringBuilder pattern if MQL5 supports it or efficient array handling).
*   **Error Handling**: If `iCustom` fails (returns INVALID_HANDLE), return `{"status":"ERROR", "msg":"Invalid Handle"}`.
