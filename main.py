from typing import List
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from dotenv import load_dotenv

load_dotenv()


# -------- Tools --------

@tool
def read_manual(query: str) -> str:
    """
    Useful for answering general questions about TaskFlow features, plans,
    troubleshooting, FAQ, or how-to guides.
    """
    file_path = "docs/taskflow_documentation.md"

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return f"Error: Documentation file '{file_path}' not found. Please ensure the file exists."


@tool
def lookup_api_specs(endpoint_type: str) -> str:
    """
    Useful ONLY when the user asks about technical API details, endpoints,
    JSON formats, or authentication.
    """
    file_path = "docs/taskflow_documentation.md"

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        if "## API Reference" in content:
            api_section = content.split("## API Reference")[1].split("## Troubleshooting")[0]
            return f"API DOCUMENTATION FOUND:\n{api_section}"
        else:
            return "Error: API Reference section not found in the file."

    except Exception as e:
        return f"Error reading docs: {e}"


TOOLS = [read_manual, lookup_api_specs]

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0, max_retries=2)

SYSTEM_MESSAGE = (
    "You are the TaskFlow Support Bot. "
    "You have access to the full TaskFlow documentation. "
    "Always use the 'read_manual' tool to verify facts before answering. "
    "If the user asks for code or API help, use 'lookup_api_specs'. "
    "If the answer is not in the docs, say 'I cannot find that in the documentation'."
)

agent = create_react_agent(llm, TOOLS, prompt=SYSTEM_MESSAGE)


def run_agent(user_input: str, history: List[BaseMessage]) -> AIMessage:
    """Single-turn agent runner."""
    try:
        result = agent.invoke(
            {"messages": history + [HumanMessage(content=user_input)]},
            config={"recursion_limit": 50}
        )
        return result["messages"][-1]
    except Exception as e:
        return AIMessage(content=f"Error: {str(e)}\n\nPlease try rephrasing.")


if __name__ == "__main__":
    print("=" * 60)
    print("TaskFlow Support Bot")
    print("=" * 60)
    print("I can answer questions about the TaskFlow documentation.")
    print("Try asking:")
    print("  - How much does the Pro plan cost?")
    print("  - Give me a Python script to create a task via API.")
    print("  - What do I do if I get error 409?")
    print()
    print("Commands: 'quit' to end")
    print("=" * 60)

    history: List[BaseMessage] = []

    while True:
        user_input = input("You: ").strip()

        if user_input.lower() in ['quit', 'exit', 'q', ""]:
            print("Goodbye!")
            break

        print("Agent: ", end="", flush=True)
        response = run_agent(user_input, history)

        # Clean print handling
        print(response.content)
        print()

        history += [HumanMessage(content=user_input), response]