import asyncio
from app.core.config import get_settings
from app.services.agent.memory import setup_memory, close_memory
from app.services.agent.graph import get_compiled_graph
from langchain_core.messages import HumanMessage

async def main():
    print("Setting up memory...")
    await setup_memory()
    
    graph = get_compiled_graph()
    
    # Session 1
    thread_id = "test-thread-123"
    config = {"configurable": {"thread_id": thread_id}}
    
    print("\n[User]: My name is Sentient-Prime")
    initial_state = {
        "workspace_id": "test",
        "query": "My name is Sentient-Prime",
        "messages": [HumanMessage(content="My name is Sentient-Prime")],
        "use_web_search": False,
    }
    
    async for chunk in graph.astream(initial_state, config=config):
        if "generate" in chunk:
            print(f"[Agent]: {chunk['generate'].get('final_answer')}")
            
    print("\n[User]: What is my name?")
    follow_up_state = {
        "workspace_id": "test",
        "query": "What is my name?",
        "messages": [HumanMessage(content="What is my name?")],
        "use_web_search": False,
    }
    
    async for chunk in graph.astream(follow_up_state, config=config):
        if "generate" in chunk:
            print(f"[Agent]: {chunk['generate'].get('final_answer')}")

    print("\nClosing memory...")
    await close_memory()

if __name__ == "__main__":
    asyncio.run(main())
