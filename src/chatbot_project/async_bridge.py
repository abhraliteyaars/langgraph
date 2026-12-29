"""Lets the sync Streamlit page use the async graph in backend_mcp.py."""
import asyncio
import queue
import threading

from langchain_core.messages import HumanMessage
from backend_mcp import build_graph, unique_threads

# one event loop, running in the background for the whole app
loop = asyncio.new_event_loop()
threading.Thread(target=loop.run_forever, daemon=True).start()

def run_async(coro):
    """Run a coroutine on the background loop and wait for its result."""
    return asyncio.run_coroutine_threadsafe(coro, loop).result()

# built once, then reused for every message
workflow = run_async(build_graph())

def get_threads():
    return run_async(unique_threads(workflow))

def get_conversation(thread_id):
    config = {'configurable': {'thread_id': thread_id}}
    state = run_async(workflow.aget_state(config))
    return state.values.get('messages', [])

def stream_chat(user_input, config):
    """Yield the reply's text as the async graph produces it."""
    q = queue.Queue()

    async def produce():
        try:
            async for chunk, metadata in workflow.astream(
                {'messages': [HumanMessage(content=user_input)]},
                config=config,
                stream_mode='messages',
            ):
                if metadata['langgraph_node'] == 'llm_chat' and chunk.text:
                    q.put(chunk.text)
        except Exception as e:
            q.put(e)
        finally:
            q.put(None)  # finished

    asyncio.run_coroutine_threadsafe(produce(), loop)

    while (item := q.get()) is not None:
        if isinstance(item, Exception):
            raise item
        yield item