from web.api.discovery import launch_discovery, LaunchDiscoveryRequest
import asyncio

async def test():
    req = LaunchDiscoveryRequest(category="crypto", timeframe="H1")
    try:
        await launch_discovery(req)
    except Exception as e:
        print("Caught Exception:", type(e), e.detail)

asyncio.run(test())
