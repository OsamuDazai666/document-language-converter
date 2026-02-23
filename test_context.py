import asyncio
from langchain.agents.factory import create_agent
from langchain.agents.middleware import dynamic_prompt, ModelRequest
from langchain_core.messages import HumanMessage
from typing import TypedDict


class FromLangToLang(TypedDict):
    from_lang: str
    to_lang: str


@dynamic_prompt
def language_converter_prompt(request: ModelRequest) -> str:
    print(request.runtime)
    print(dir(request.runtime))
    try:
        print(request.runtime.context)
        print(type(request.runtime.context))
    except Exception as e:
        print("Error accessing context", e)
    return "prompt"


agent = create_agent(
    model="gpt-4o",
    middleware=[language_converter_prompt],
    context_schema=FromLangToLang,
)

try:
    agent.invoke(
        {"messages": [HumanMessage(content="Hello")]},
        {"configurable": {"context": {"from_lang": "English", "to_lang": "Urdu"}}},
    )
except Exception as e:
    print("Error:", e)
    import traceback

    traceback.print_exc()
