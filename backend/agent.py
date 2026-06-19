from dotenv import load_dotenv
from openai import OpenAI, RateLimitError

import os
import json
import requests
import ast
import operator
import time

# ==========================
# ENVIRONMENT
# ==========================

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError(
        "GEMINI_API_KEY not found. Please add it to your .env file."
    )

client = OpenAI(
    api_key=api_key,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

# ==========================
# WEATHER TOOL
# ==========================

def get_weather(city: str):

    try:

        url = f"https://wttr.in/{city}?format=j1"

        response = requests.get(
            url,
            timeout=10,
            headers={
                "User-Agent": "Mozilla/5.0"
            }
        )

        if response.status_code != 200:
            return "Weather service unavailable"

        data = response.json()

        current = data["current_condition"][0]

        temp = current["temp_C"]
        desc = current["weatherDesc"][0]["value"]

        return f"{desc}, {temp}°C"

    except Exception as e:
        return str(e)

# ==========================
# COMMAND TOOL
# ==========================

def run_command(command: str):
    try:
        result = os.popen(command).read()

        if result.strip() == "":
            return "Command executed successfully"

        return result

    except Exception as e:
        return str(e)

# ==========================
# SAFE CALCULATOR TOOL
# ==========================

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
}

def safe_eval(node):
    if isinstance(node, ast.Constant):
        return node.value

    if isinstance(node, ast.BinOp):
        return OPERATORS[type(node.op)](
            safe_eval(node.left),
            safe_eval(node.right)
        )

    if isinstance(node, ast.UnaryOp):
        return OPERATORS[type(node.op)](
            safe_eval(node.operand)
        )

    raise TypeError("Unsupported expression")

def calculator(expression: str):
    try:
        tree = ast.parse(expression, mode="eval")
        result = safe_eval(tree.body)
        return str(result)

    except Exception as e:
        return f"Calculation Error: {e}"

# ==========================
# WIKIPEDIA TOOL
# ==========================
import wikipediaapi

wiki = wikipediaapi.Wikipedia(
    language='en',
    user_agent='MyAIAgent/1.0'
)

def search_wikipedia(query: str):
    try:
        page = wiki.page(query)

        if not page.exists():
            return "Wikipedia article not found"

        return {
            "title": page.title,
            "summary": page.summary[:1500],
            "url": page.fullurl
        }

    except Exception as e:
        return str(e)

# ==========================
# AVAILABLE TOOLS
# ==========================

available_tools = {
    "get_weather": get_weather,
    "run_command": run_command,
    "calculator": calculator,
    "search_wikipedia": search_wikipedia,
}

# ==========================
# SYSTEM PROMPT
# ==========================

SYSTEM_PROMPT = """
You are a helpful AI assistant.

You work in four modes:

1. plan
2. action
3. observe
4. output

Rules:

- Always return valid JSON.
- Think step by step.
- One action at a time.
- Never skip planning.
- Use tools whenever required.

Output Format:

{
    "step":"plan|action|output",
    "content":"message",
    "function":"tool_name",
    "input":"tool_input"
}

Available Tools:

1. get_weather(city)
   Returns weather information.

2. calculator(expression)
   Solves mathematical expressions.

3. search_wikipedia(query)
   Returns Wikipedia summary.

4. run_command(command)
   Executes a system command.

Example:

User: What is 25*10?

{
    "step":"plan",
    "content":"User wants a calculation."
}

{
    "step":"action",
    "function":"calculator",
    "input":"25*10"
}
"""

# ==========================
# RATE LIMIT SAFE CALL
# ==========================

def call_llm(messages):

    MAX_RETRIES = 5

    for attempt in range(MAX_RETRIES):

        try:
            response = client.chat.completions.create(
                model="gemini-2.5-flash-lite",
                response_format={"type": "json_object"},
                messages=messages
            )

            return response

        except RateLimitError as e:

            wait_time = 2 ** attempt

            print(
                f"⚠️ Rate limit exceeded. Retrying in {wait_time}s..."
            )

            print("FULL ERROR:", e)

            time.sleep(wait_time)

        except Exception as e:

            print("FULL ERROR:", e)

            return None
                

# ==========================
# CHAT HISTORY
# ==========================

messages = [
    {
        "role": "system",
        "content": SYSTEM_PROMPT
    }
]
MAX_HISTORY = 20

if len(messages) > MAX_HISTORY:
    messages = [messages[0]] + messages[-19:]
# ==========================
# AGENT LOOP
# ==========================

def run_agent(query):

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    messages.append(
        {
            "role": "user",
            "content": query
        }
    )
    agent_steps = []

    final_answer = ""

    while True:

        response = call_llm(messages)

        if response is None:
            return "Error calling Gemini"

        assistant_response = (
            response.choices[0].message.content
        )

        messages.append(
            {
                "role": "assistant",
                "content": assistant_response
            }
        )

        try:
            parsed_response = json.loads(
                assistant_response
            )

        except Exception:
            return assistant_response

        step = parsed_response.get("step")



        # PLAN
        if step == "plan":
            agent_steps.append({
        "type": "plan",
        "content": parsed_response.get("content")
    })
            continue

        # ACTION
        elif step == "action":

            tool_name = parsed_response.get("function")
            tool_input = parsed_response.get("input")

            agent_steps.append({
                "type": "tool",
                "content": f"{tool_name}({tool_input})"
            })

            if tool_name not in available_tools:

                return {
                    "answer": f"Tool '{tool_name}' not found",
                    "steps": agent_steps
                }

            output = available_tools[
                tool_name
            ](tool_input)

            agent_steps.append({
                "type": "observe",
                "content": str(output)
            })

            messages.append(
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "step": "observe",
                            "output": output
                        }
                    )
                }
            )

            continue

        # OUTPUT
        elif step == "output":

            final_answer = parsed_response.get(
                "content"
            )

            return {
                "answer": final_answer,
                "steps": agent_steps
            }

if __name__ == "__main__":

 while True:

    query = input("\n> ")

    if query.lower() in ["exit", "quit"]:
            break

    result = run_agent(query)

    print("\n🤖", result)

        