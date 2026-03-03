import asyncio
from web.api.results import get_summary_statistics

async def test():
    try:
        await get_summary_statistics()
    except Exception as e:
        print("Exception Caught:")
        print("Status code:", getattr(e, "status_code", "Unknown"))
        print("Detail:", getattr(e, "detail", "Unknown"))

asyncio.run(test())
